"""TNMP meter assignment, dated NEC supply, dispatch and browser/worker contracts."""
from copy import deepcopy
from io import BytesIO
import json
from zipfile import ZipFile

import cvxpy as cp
import numpy as np
import pandas as pd
import pytest

from src.billing import tnmp_tx as tnmp
from src.billing.regional import calculate_cycle
from src.billing.regional_math import BillingMath
from src.dispatch.regional import optimize_cycle
from src.local_web.regional_study import defaults, prepare
from test_local_web import service, wait_for_study
from test_regional_carbon_browser import node
from test_regional_study import browser_request
from tools.run_regional_validation import case_request


def month(day="2025-10-01"):
    start = pd.Timestamp(day, tz="America/Chicago")
    return pd.date_range(start, start + pd.offsets.MonthBegin(), freq="15min", inclusive="left")


def account(plan=tnmp.SMALL, day="2025-10-01"):
    return tnmp.hypothetical_defaults(plan, day=day)


@pytest.mark.parametrize("plan", [tnmp.RES, tnmp.SMALL])
def test_quantity_and_symbolic_charge_parity(plan):
    a, idx = account(plan), month()
    imports = np.zeros(len(idx))
    imports[:1000] = 4
    bill = calculate_cycle(tnmp.UTILITY, idx, imports, np.zeros(len(idx)), a)
    metrics = bill["metrics"]
    assert (metrics["scheduled_read"], metrics["delivery_bill_date"], metrics["bill_date"]) == (
        "2025-10-31", "2025-11-01", "2025-11-01")
    assert metrics["efl_date"] == "2025-11-01" and len(metrics["efl_sha256"]) == 64
    assert bill["lines"]["rep_base_charge"] == 7.50
    assert bill["lines"]["rep_energy"] == 74.10
    assert bill["next_state"] == {} and bill["is_complete_bill"] is False
    if plan == tnmp.RES:
        # TNMP's Public Utility Commission filing publishes $79.91 at 1,000 kWh.
        assert bill["total_usd"] == pytest.approx(79.91 + 7.50 + 74.10, abs=.02)
    symbolic = tnmp.charge_lines(idx, cp.Constant(imports), cp.Constant(np.zeros(len(idx))), a,
                                math=BillingMath(idx, convex=True, power_bound=5))
    assert {k: float(getattr(v, "value", v)) for k, v in symbolic["lines"].items()} == pytest.approx(bill["unrounded_lines"])


@pytest.mark.parametrize("demand", [True, -1, 5.001, None, "5", float("nan"), float("inf")])
def test_small_requires_utility_demand(demand):
    a = {**account(), "monthly_peak_kw": {"2025-10": demand}}
    with pytest.raises(ValueError, match="documented TNMP demand"):
        tnmp.validate_account(a, month())


@pytest.mark.parametrize("changes", [
    {"tariff": "nec_aep_central_small"}, {"supply": "TNMP"}, {"meter_cycle": "01"}, {"account_source": " "},
    {"meter_count": True}, {"voltage_v": 480}, {"phase": "three"}, {"kw_source": ""}, {"export_mode": "buyback"},
    {"opening_credit_kwh": 2}, {"provisional_assumptions_accepted": True}, {"rate_evidence_mode": "provisional"},
    {"tax_treatment": "exempt"}, {"eligibility_confirmed": False}, {"scheduled_read_confirmed": False},
    {"ordinary_service_confirmed": False}, {"retail_enrollment_confirmed": 1},
    {"cycle_kind": "final"}, {"bill_date": "2025-10-31"}, {"bill_date": "2025-12-02"},
])
def test_reject_unsupported_account(changes):
    with pytest.raises(ValueError):
        tnmp.validate_account({**account(), **changes}, month())


def test_independent_native_demand_boundary_and_direct_dispatch():
    a, idx = account(), month()
    tnmp.validate_account(a, idx)
    tnmp.validate_native_load(a, [5.0])
    frame = pd.DataFrame({"timestamp": idx, "native_load_kw": 5.001, "pv_available_kw": 2.0})
    with pytest.raises(ValueError, match="at or below 5"):
        optimize_cycle(frame, tnmp.UTILITY, a)
    with pytest.raises(ValueError, match="at or below 5"):
        calculate_cycle(tnmp.UTILITY, idx, np.full(len(idx), 5.001), np.zeros(len(idx)), a)
    # Residential service has no small-commercial threshold.
    tnmp.validate_native_load(account(tnmp.RES), [6.5])
    frame["native_load_kw"] = 4.
    for opt in ({"grid_charging": True}, {"export_enabled": True}):
        with pytest.raises(ValueError, match="zero export"):
            optimize_cycle(frame, tnmp.UTILITY, a, **opt)


@pytest.mark.parametrize("day,count", [("2025-11-01", 2884), ("2026-03-01", 2972)])
def test_calendar_dst_and_missing_intervals(day, count):
    idx, a = month(day), account(day=day)
    assert len(idx) == count
    for bad in [idx[1:], idx.delete(35), idx.insert(2, idx[2]), idx.tz_convert("UTC"), idx[::2]]:
        with pytest.raises(ValueError, match="consecutive"):
            tnmp.validate_account(a, bad)


def test_storage_and_settlement_guards():
    a, idx = account(), month()
    equipment = dict(pv=True, battery=True, no_battery_export=True, renewable_only_charging=True)
    tnmp.validate_account(a, idx, equipment)
    for changes in [{"der_ordinary_service_confirmed": False}, {"der_activation_date": "2025-10-02"},
                    {"der_eligibility_source": ""}]:
        with pytest.raises(ValueError):
            tnmp.validate_account({**a, **changes}, idx, equipment)
    for field in ("pv", "no_battery_export", "renewable_only_charging"):
        with pytest.raises(ValueError):
            tnmp.validate_account(a, idx, {**equipment, field: False})
    for exports, state in [(np.ones(len(idx)), {}), (np.zeros(len(idx)), {"credits": 0})]:
        with pytest.raises(ValueError):
            calculate_cycle(tnmp.UTILITY, idx, np.ones(len(idx)), exports, a, state=state)
    with pytest.raises(ValueError):
        calculate_cycle(tnmp.UTILITY, idx, np.full(len(idx), np.nan), np.zeros(len(idx)), a)


def test_plan_gaps_and_browser_bill_dates():
    for plan in (tnmp.RES, tnmp.SMALL):
        with pytest.raises(ValueError):
            tnmp.validate_account(account(plan, "2026-12-01"), month("2026-12-01"))
    with pytest.raises(ValueError, match="retail price"):
        tnmp.validate_account(account(day="2026-10-01"), month("2026-10-01"))
    r = defaults(tnmp.UTILITY, "commercial")
    plan = next(p for p in tnmp.catalog() if p["id"] == tnmp.SMALL)
    check = """
    const {regionalSeparateBillingDates:check}=require('./src/local_web/static/regional.js');
    const {plan,cycle}=JSON.parse(require('fs').readFileSync(0,'utf8'));
    check(plan,cycle);
    try {check(plan,{...cycle,bill_date:cycle.end_date});} catch(e){console.log(JSON.stringify(e.message));}
    """
    assert "invoice" in node(check, {"plan": plan, "cycle": r["billing_cycles"][0]})


@pytest.mark.parametrize("plan", [tnmp.RES, tnmp.SMALL])
def test_gap_cannot_be_submitted_as_an_annual_case(plan):
    kind = "residential" if plan == tnmp.RES else "commercial"
    with pytest.raises(ValueError, match="Full-year"):
        case_request(tnmp.UTILITY, kind, "annual", plan=plan)


def test_delayed_retail_statements_remain_distinct_across_cycles():
    r = case_request(tnmp.UTILITY, "residential", "custom", start_date="2026-03-01", end_date="2026-04-30")
    cycles = r["billing_cycles"]
    assert [cycle["bill_date"] for cycle in cycles] == ["2026-05-01", "2026-05-02"]
    cycles[1]["bill_date"] = cycles[0]["bill_date"]
    with pytest.raises(ValueError, match="successive"):
        prepare(r)


def test_independent_region_and_cycle_inputs():
    r = browser_request(case_request(tnmp.UTILITY, "commercial", "monthly"))
    identity = r["regional_account"]
    assert (identity["distribution_utility"], identity["state_jurisdiction"], identity["grid_operator"],
            identity["retail_supplier"], identity["wholesale_pricing_location"]) == (
                tnmp.UTILITY, "TX", "ERCOT", "NEC Co-op Energy", None)
    for changes in [{"retail_supplier": "TNMP"}, {"state_jurisdiction": "NM"}, {"grid_operator": "PJM"},
                    {"wholesale_pricing_location": {"zone": "NORTH"}}]:
        with pytest.raises(ValueError):
            prepare({**r, "regional_account": {**identity, **changes}})
    with pytest.raises(ValueError, match="overrides"):
        bad = deepcopy(r)
        bad["billing_cycles"][0]["account_overrides"] = {"monthly_peak_kw": {"2025-10": 3}}
        prepare(bad)
    with pytest.raises(ValueError):
        prepare({**r, "operating_contract": {**r["operating_contract"], "grid_charging_confirmed": True}})


def test_worker_save_restore_and_csv_zip(service):
    _, call, headers = service
    r = case_request(tnmp.UTILITY, "commercial", "monthly")
    r["solar"]["dc_capacity_kw"] = r["pv_capacity_kw"] = 0
    r.update(battery=None, ess=None)
    r["operating_contract"]["renewable_only_charging"] = False
    req = browser_request(r)
    path = "/api/studies/" + call("/api/v1/regional/studies", req, headers)["id"]
    study = wait_for_study(call, path.split("/")[-1])
    assert study["status"] == "completed", study.get("error")
    result = study["result"]
    bill = result["billing"]["grid_only"][0]
    assert (bill["metrics"]["documented_demand_kw"], bill["metrics"]["tnmp_schedule"]) == (5, "secondary_le_5_kw")
    with ZipFile(BytesIO(call(path + "/tables.zip"))) as archive:
        assert json.loads(archive.read("result-manifest.json")) == result
        for table in result["tables"]:
            name = table["id"] + ".csv"
            assert archive.read(name) == call(path + "/tables/" + name)
    call(path + "/save", {"name": "TNMP cycle 99"}, headers)
    assert call(path)["saved"] and browser_request(call(path + "/request.json")) == req
