"""AEP Central service, evidenced monthly kW, NEC dates and regional integration."""
from copy import deepcopy
from io import BytesIO
from zipfile import ZipFile
import json

import cvxpy as cp
import numpy as np
import pandas as pd
import pytest

from src.billing import aep_tx_central as model
from src.billing.regional import calculate_cycle
from src.billing.regional_math import BillingMath
from src.billing.texas_retail import calendar_cycle
from src.dispatch.regional import optimize_cycle
from src.local_web.regional_study import prepare
from test_local_web import service, wait_for_study
from test_regional_carbon_browser import node
from test_regional_study import browser_request
from tools.run_regional_validation import case_request

UTIL, RES, SMALL = model.UTILITY, model.RES, model.SMALL


def month(day="2025-06-01"):
    start = pd.Timestamp(day, tz="America/Chicago")
    return pd.date_range(start, start + pd.offsets.MonthBegin(), freq="15min", inclusive="left")


def account(plan=SMALL):
    return model.hypothetical_defaults(plan, day="2025-06-01")


@pytest.mark.parametrize("plan", [RES, SMALL])
def test_numeric_symbolic_and_separate_bill_dates(plan):
    a, idx = account(plan), month()
    native = np.ones(len(idx))
    exports = np.zeros(len(idx))
    bill = calculate_cycle(UTIL, idx, native, exports, a)
    lines = bill["unrounded_lines"]
    assert lines["rep_energy"] == pytest.approx(720 * 0.1022)
    assert lines["rep_base_charge"] == 7.50
    base = sum(
        lines["aep_central_" + k]
        for k in ("customer_charge", "metering_charge", "distribution_system_charge")
    )
    assert lines["aep_central_income_tax_refund"] == pytest.approx(-0.008135 * base)
    assert (
        not bill["is_complete_bill"]
        and bill["next_state"] == {}
        and bill["rate_evidence_status"] == "verified"
    )
    assert bill["metrics"]["delivery_bill_date"] == "2025-06-30"
    assert len(bill["metrics"]["efl_sha256"]) == 64
    symbolic = model.charge_lines(
        idx, cp.Constant(native), cp.Constant(exports), a, math=BillingMath(idx, convex=True, power_bound=10)
    )
    assert {k: float(getattr(v, "value", v)) for k, v in symbolic["lines"].items()} == pytest.approx(lines)
    next_bill = calculate_cycle(UTIL, idx, native, exports, {**a, "bill_date": "2025-07-01"})
    assert next_bill["metrics"]["rep_usd_per_kwh"] == 0.1032
    assert next_bill["metrics"]["efl_sha256"] != bill["metrics"]["efl_sha256"]
    assert {k: v for k, v in next_bill["lines"].items() if k.startswith("aep_central_")} == {
        k: v for k, v in bill["lines"].items() if k.startswith("aep_central_")
    }


@pytest.mark.parametrize("day,count", [("2025-11-01", 2884), ("2026-03-01", 2972)])
def test_dst_and_incomplete_cycles(day, count):
    idx = month(day)
    assert len(idx) == count
    a = model.hypothetical_defaults(RES, day=day)
    assert calendar_cycle(a, idx, "AEP Texas Central")[0].isoformat() == day
    model.validate_account(a, idx)
    for wrong in (idx[1:], idx.insert(4, idx[4]), idx.delete(22), idx.tz_convert("UTC"), idx[::2]):
        with pytest.raises(ValueError, match="consecutive"):
            model.validate_account(a, wrong)


@pytest.mark.parametrize(
    "change",
    [
        {"meter_cycle": "01"},
        {"central_territory_confirmed": False},
        {"supply": "AEP Texas"},
        {"tariff": "nec_houston_small"},
        {"export_mode": "buyback"},
        {"phase": "three"},
        {"meter_count": True},
        {"account_source": "  "},
        {"eligibility_confirmed": False},
        {"scheduled_read_confirmed": False},
        {"retail_enrollment_confirmed": 1},
        {"ordinary_service_confirmed": False},
        {"opening_credit_kwh": 0.1},
        {"tax_treatment": "tax_exempt"},
        {"cycle_kind": "final"},
        {"kw_source": ""},
        {"kw_records": {}},
        {"bill_date": "2025-06-28"},
        {"bill_date": "2025-09-01"},
        {"provisional_assumptions_accepted": True},
    ],
)
def test_reject_unverified_accounts(change):
    with pytest.raises(ValueError):
        model.validate_account({**account(), **change}, month())


def row(peak, previous):
    return dict(current_peak_kw=peak, prior_11_max_kw=previous)


@pytest.mark.parametrize("current,previous", [(10, 8), (10.01, 8), (8, 10.01), (True, 8), (8, float("nan"))])
def test_distinct_supplier_and_delivery_thresholds(current, previous):
    a = account()
    a["kw_records"] = {"2025-06": row(current, previous)}
    with pytest.raises(ValueError):
        model.validate_account(a, month())


def test_prior_ten_is_eligible_and_overlapping_records_must_agree():
    a = account()
    a["kw_records"] = {"2025-06": row(9.999, 10)}
    model.validate_account(a, month())
    model.validate_native_load(a, [9.999])
    for invalid in [10, -1, float("inf"), float("nan")]:
        with pytest.raises(ValueError):
            model.validate_native_load(a, [invalid])
    a["kw_records"]["2025-05"] = row(8, 8)
    with pytest.raises(ValueError, match="conflict"):
        model.validate_account(a, month())
    a["kw_records"]["2025-05"] = row(8, 10)
    model.validate_account(a, month())
    a["kw_records"]["2025-05"] = row(10.1, 10)
    with pytest.raises(ValueError):
        model.validate_account(a, month())


@pytest.mark.parametrize("day", ["2026-01-01", "2026-07-01", "2026-08-01", "2026-12-01"])
def test_incomplete_delivery_coverage_blocks_even_with_later_retail_bill(day):
    idx = month(day)
    a = model.hypothetical_defaults(RES, day=day)
    a["bill_date"] = (idx[-1] + pd.Timedelta(minutes=15)).date().isoformat()
    with pytest.raises(ValueError):
        model.validate_account(a, idx)


def test_aep_month_and_nec_invoice_are_separate_for_a_january_read():
    a = model.hypothetical_defaults(SMALL, day="2025-01-01")
    idx = month("2025-01-01")
    with pytest.raises(ValueError, match="NEC"):
        model.validate_account(a, idx)
    v = calculate_cycle(UTIL, idx, np.ones(len(idx)), np.zeros(len(idx)), {**a, "bill_date": "2025-02-01"})
    assert v["metrics"]["aep_delivery_billing_month"] == "2025-01-01"
    assert v["metrics"]["efl_date"] == "2025-02-01"


def test_renewable_and_settlement_boundaries():
    idx, a = month(), account(RES)
    equipment = dict(pv=True, battery=True, renewable_only_charging=True, no_battery_export=True)
    model.validate_account(a, idx, equipment)
    for changes in [
        {"der_activation_date": "2025-06-02"},
        {"der_ordinary_service_confirmed": False},
        {"der_eligibility_source": ""},
    ]:
        with pytest.raises(ValueError):
            model.validate_account({**a, **changes}, idx, equipment)
    for key in equipment:
        if key == "battery":
            continue
        with pytest.raises(ValueError):
            model.validate_account(a, idx, {**equipment, key: False})
    with pytest.raises(ValueError, match="zero export"):
        calculate_cycle(UTIL, idx, np.ones(len(idx)), np.ones(len(idx)), a)
    with pytest.raises(ValueError, match="carried"):
        calculate_cycle(UTIL, idx, np.ones(len(idx)), np.zeros(len(idx)), a, state={"credit": 0})
    with pytest.raises(ValueError, match="finite"):
        calculate_cycle(UTIL, idx, np.full(len(idx), np.nan), np.zeros(len(idx)), a)


def test_browser_configuration_rejects_other_territories_and_hidden_demand():
    r = browser_request(case_request(UTIL, "commercial", "monthly", plan=SMALL))
    assert r["regional_account"]["distribution_utility"] == UTIL
    assert r["regional_account"]["retail_supplier"] == "NEC Co-op Energy"
    assert r["regional_account"]["grid_operator"] == "ERCOT"
    for identity in [
        {"grid_operator": "PJM"},
        {"retail_supplier": "AEP Texas Central"},
        {"wholesale_pricing_location": {"zone": "SOUTH"}},
        {"state_jurisdiction": "OH"},
    ]:
        with pytest.raises(ValueError):
            prepare({**r, "regional_account": {**r["regional_account"], **identity}})
    for changes in [
        {"tariff_comparisons": [RES]},
        {"carbon": {"source": "electricity_maps"}},
        {"operating_contract": {**r["operating_contract"], "grid_charging_confirmed": True}},
    ]:
        with pytest.raises(ValueError):
            prepare({**r, **changes})
    bad = deepcopy(r)
    bad["billing_cycles"][0]["account_overrides"] = {"central_territory_confirmed": True}
    with pytest.raises(ValueError, match="overrides"):
        prepare(bad)
    bad = deepcopy(r)
    bad["load"].update(mode="constant", power_kw=10.01, archetype="office", csv=None)
    with pytest.raises(ValueError, match="strictly below"):
        prepare(bad)


@pytest.mark.parametrize("plan,usage,total", [(RES, 1000, 165.48), (SMALL, 1500, 228.27)])
def test_june_independent_component_rounded_benchmarks(plan, usage, total):
    idx = month()
    imports = np.zeros(len(idx))
    imports[: int(usage)] = 4
    b = calculate_cycle(UTIL, idx, imports, np.zeros(len(idx)), account(plan))
    assert b["total_usd"] == total
    assert b["metrics"]["aep_delivery_billing_month"] == "2025-06-01"
    assert b["metrics"]["aep_meter_cycle"] == "31"


def test_year_with_next_day_nec_bills_and_browser_coverage():
    r = case_request(UTIL, "residential", "annual", plan=RES)
    cycles = r["billing_cycles"]
    assert len(cycles) == 12 and (cycles[0]["bill_date"], cycles[-1]["bill_date"]) == (
        "2025-02-01",
        "2026-01-01",
    )
    plan = next(p for p in model.catalog() if p["id"] == RES)
    check = """
        const {regionalSeparateBillingDates:check}=require('./src/local_web/static/regional.js');
        const {plan,cycles}=JSON.parse(require('fs').readFileSync(0,'utf8'));
        for (const c of cycles) check(plan,c);
        const errors=[];
        for (const date of ['2025-01-31','2025-04-01']) {
          try { check(plan,{...cycles[0],bill_date:date}); }
          catch(e){errors.push(e.message);}
        }
        console.log(JSON.stringify(errors));
    """
    assert len(node(check, {"plan": plan, "cycles": cycles})) == 2
    cycles[0]["bill_date"] = cycles[1]["bill_date"]
    with pytest.raises(ValueError, match="successive"):
        prepare(r)
    with pytest.raises(ValueError, match="Full-year"):
        case_request(UTIL, "commercial", "annual", plan=SMALL)


def test_direct_dispatch_enforces_account_before_solar_can_reduce_imports():
    idx = month()
    frame = pd.DataFrame({"timestamp": idx, "native_load_kw": 10.0, "pv_available_kw": 2.0})
    a = account()
    with pytest.raises(ValueError, match="strictly below"):
        optimize_cycle(frame, UTIL, a)
    frame["native_load_kw"] = 8.0
    for options in ({"export_enabled": True}, {"grid_charging": True}):
        with pytest.raises(ValueError, match="zero export"):
            optimize_cycle(frame, UTIL, a, **options)
    with pytest.raises(ValueError, match="installation approval"):
        optimize_cycle(frame, UTIL, {**a, "der_ordinary_service_confirmed": False}, equipment={"pv": False})


def test_queued_saved_account_and_downloaded_bytes(service):
    _, call, headers = service
    r = case_request(UTIL, "commercial", "monthly", plan=SMALL)
    r["solar"]["dc_capacity_kw"] = r["pv_capacity_kw"] = 0
    r.update(battery=None, ess=None)
    r["operating_contract"]["renewable_only_charging"] = False
    req = browser_request(r)
    path = "/api/studies/" + call("/api/v1/regional/studies", req, headers)["id"]
    study = wait_for_study(call, path.split("/")[-1])
    assert study["status"] == "completed", study.get("error")
    v = study["result"]
    bill = v["billing"]["grid_only"][0]
    assert (
        bill["metrics"]["current_peak_kw"] == 8
        and bill["metrics"]["aep_central_schedule"] == "secondary_le_10_kw"
    )
    assert bill["metrics"]["bill_date"] == req["end_date"] and not bill["is_complete_bill"]
    with ZipFile(BytesIO(call(path + "/tables.zip"))) as archive:
        assert json.loads(archive.read("result-manifest.json")) == v
        for table in v["tables"]:
            name = table["id"] + ".csv"
            assert archive.read(name) == call(path + "/tables/" + name)
    call(path + "/save", {"name": "AEP Texas Central NEC acceptance"}, headers)
    assert call(path)["saved"] and browser_request(call(path + "/request.json")) == req
