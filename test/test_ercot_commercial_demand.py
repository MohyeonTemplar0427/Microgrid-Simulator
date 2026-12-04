"""Retail enrollment, delivery demand, calendar and worker acceptance for ERCOT businesses."""
from copy import deepcopy
from decimal import Decimal as D, ROUND_HALF_UP
from io import BytesIO
import json
from zipfile import ZipFile

import cvxpy as cp
import numpy as np
import pandas as pd
import pytest

from src.billing.regional import adapter, calculate_cycle
from src.billing.regional_math import BillingMath
from src.billing.texas_business import CENTRAL, HOUSTON, TNMP
from src.dispatch.regional import optimize_cycle
from src.local_web.regional_study import prepare
from test_local_web import service, wait_for_study
from test_regional_study import browser_request
from tools.run_regional_validation import case_request

OFFERS = [(CENTRAL, "ambit_central"), (HOUSTON, "ambit_houston"), (TNMP, "ambit_tnmp")]


def month(day):
    start = pd.Timestamp(day, tz="America/Chicago")
    return pd.date_range(start, start + pd.offsets.MonthBegin(), freq="15min", inclusive="left")


@pytest.mark.parametrize("utility,stem,day,delivery,expected_ncp,billed", [
    (CENTRAL, "ambit_central", "2025-06-01", "248.290032360", 18, 24),
    (HOUSTON, "ambit_houston", "2026-04-01", "219.203960", 20, 20),
    (TNMP, "ambit_tnmp", "2025-10-01", "351.168384", 18, 24),
])
@pytest.mark.parametrize("term,price", [(12, ".129"), (24, ".115")])
def test_independent_4000_kwh_delivery_and_signed_supply(utility, stem, day, delivery, expected_ncp, billed, term, price):
    module = adapter(utility)
    account = module.hypothetical_defaults(f"{stem}_{term}_demand", day=day)
    if utility == HOUSTON:
        account["interval_power_factor"] = .90
    index = month(day)
    load = np.zeros(len(index))
    load[:888] = 18
    load[888] = 16
    bill = calculate_cycle(utility, index, load, load * 0, account)
    assert bill["import_kwh"] == 4000
    assert bill["metrics"]["measured_ncp"] == expected_ncp
    assert bill["metrics"]["billed_demand"] == billed
    assert bill["next_state"]["prior_ncp"] == [30.] * 10 + [expected_ncp]
    assert bill["unrounded_total_usd"] == pytest.approx(float(D(delivery) + 4000 * D(price)), abs=1e-9)
    assert bill["is_complete_bill"] is False and bill["excluded_components"] and bill["lines"]["rep_low_usage_fee"] == 0
    symbolic = module.charge_lines(index, cp.Constant(load), cp.Constant(load * 0), account,
                                   math=BillingMath(index, convex=True, power_bound=50))
    assert symbolic["lines"] == pytest.approx(bill["unrounded_lines"])
    assert symbolic["next_state"] == bill["next_state"]


@pytest.mark.parametrize("term,expected", [(12, ("17.3", "19.2", "19.1")), (24, ("15.9", "17.8", "17.7"))])
def test_central_efl_published_unit_prices(term, expected):
    offer = adapter(CENTRAL).BUSINESS.offers[f"ambit_central_{term}_demand"]
    for (usage, demand), published in zip(((1500, 7), (2500, 11), (3500, 16)), expected):
        # The disclosure's first premise falls on a different delivery schedule.
        delivery = D("5.61") + usage * D(".040597") if demand <= 10 else D("21.82") + usage * D(".000733") + demand * D("12.121062")
        cents = (delivery / usage + D(offer["per_kwh"])) * 100
        assert cents.quantize(D(".1"), rounding=ROUND_HALF_UP) == D(published)


@pytest.mark.parametrize("utility,stem", OFFERS)
def test_meter_contract_evidence_and_usage_fee(utility, stem):
    module = adapter(utility)
    plan = stem + "_24_demand"
    index = month("2025-10-01")
    account = module.hypothetical_defaults(plan, day="2025-10-01")
    zeros = np.zeros(len(index))
    load = zeros.copy()
    load[:200] = 25  # 1,250 kWh exactly.
    assert calculate_cycle(utility, index, load, zeros, account)["lines"]["rep_low_usage_fee"] == 0
    load[0] -= .004
    assert calculate_cycle(utility, index, load, zeros, account)["lines"]["rep_low_usage_fee"] == 9.99
    invalid = [{"enrollment_peak_kw": 50}, {"prior_ncp": [20] * 10}, {"contract_start": "2025-10-02"},
               {"history_through_month": "2025-08-01"}, {"territory_confirmed": False}, {"supply": "ERCOT"},
               {"export_mode": "buyback"}, {"opening_credit_usd": 1}, {"bill_date": "2025-10-30"}]
    if utility == HOUSTON:
        invalid.extend([{"power_factor_source": ""}, {"interval_power_factor": .02}, {"interval_power_factor": 1.01}])
    if utility == TNMP:
        invalid.extend([{"annual_load_factors": {"2026": .4}}, {"load_factor_source": ""}])
    for change in invalid:
        with pytest.raises(ValueError):
            calculate_cycle(utility, index, load, zeros, {**account, **change})
    with pytest.raises(ValueError, match="50 kW"):
        calculate_cycle(utility, index, zeros + 50, zeros, account)
    with pytest.raises(ValueError, match="grid-only"):
        calculate_cycle(utility, index, load, zeros, account, equipment={"battery": True})
    with pytest.raises(ValueError, match="zero export"):
        calculate_cycle(utility, index, load, zeros + 1, account)
    with pytest.raises(ValueError):
        module.validate_account(account, index.delete(32))
    inputs = pd.DataFrame(dict(timestamp=index, native_load_kw=load, pv_available_kw=zeros + 1))
    with pytest.raises(ValueError, match="grid-only"):
        optimize_cycle(inputs, utility, account, equipment={"pv": False})


@pytest.mark.parametrize("utility,stem", OFFERS)
def test_coverage_and_browser_account_round_trip(utility, stem):
    module = adapter(utility)
    new = [p for p in module.catalog() if p["id"].startswith(stem) and p["id"].endswith("_demand")]
    assert len(new) == 2
    for plan in new:
        assert plan["equipment_modes"] == ["grid_only"]
        assert plan["coverage"][0]["start"] == "2025-06-01"
        if "_12_" in plan["id"]:
            assert plan["coverage"][-1]["end"] == "2026-04-30"
        request = case_request(utility, "commercial", "custom", plan=plan["id"], start_date="2025-10-01", end_date="2025-10-31")
        restored = browser_request(request)
        grid, load, cycles, _ = prepare(restored)
        assert len(grid.index) == 2976 and load.max() == 24 and len(cycles) == 1
        assert restored["account"] == request["account"] and restored["regional_account"]["retail_supplier"] == "Ambit Texas, LLC"
        broken = deepcopy(restored)
        broken["billing_cycles"][0]["account_overrides"] = {"prior_ncp": [1] * 11}
        with pytest.raises(ValueError, match="overrides"):
            prepare(broken)
        with pytest.raises(ValueError):
            module.validate_account(module.hypothetical_defaults(plan["id"], day="2025-05-01"), month("2025-05-01"))


def test_tnmp_december_assignment_and_continuous_history():
    def one_month(first, last):
        return case_request(TNMP, "commercial", "custom", plan="ambit_tnmp_24_demand", start_date=first, end_date=last)
    request = one_month("2025-12-01", "2025-12-31")
    january = one_month("2026-01-01", "2026-01-31")
    request.update(end_date=january["end_date"], billing_cycles=request["billing_cycles"] + january["billing_cycles"])
    request["load"].update(mode="constant", power_kw=18., archetype="office", csv=None, source="Hypothetical continuous 18 kW business")
    request["account"]["annual_load_factors"] = {"2025": .25, "2026": .4}
    assert prepare(request)
    assert request["billing_cycles"][0]["bill_date"] == "2026-01-02"
    request["account"]["annual_load_factors"].pop("2025")
    with pytest.raises(ValueError, match="load-factor"):
        prepare(request)


def test_houston_worker_replay_and_downloads(service):
    _, call, headers = service
    request = browser_request(case_request(HOUSTON, "commercial", "custom", plan="ambit_houston_24_demand",
                              start_date="2025-10-01", end_date="2025-11-30"))
    study_id = call("/api/v1/regional/studies", request, headers)["id"]
    path = "/api/studies/" + study_id
    record = wait_for_study(call, study_id)
    assert record["status"] == "completed", record.get("error")
    result = record["result"]
    bills = result["billing"]["grid_only"]
    assert len(bills) == 2 and bills[1]["next_state"]["prior_ncp"] == [30.] * 9 + [25., 25.]
    assert all(b["metrics"]["demand_unit"] == "kVA" and b["metrics"]["efl_sha256"] for b in bills)
    with ZipFile(BytesIO(call(path + "/tables.zip"))) as archive:
        assert json.loads(archive.read("result-manifest.json")) == result
        for table in result["tables"]:
            name = table["id"] + ".csv"
            assert archive.read(name) == call(path + "/tables/" + name)
    call(path + "/save", {"name": "Houston 24 kW office"}, headers)
    assert call(path)["saved"] and browser_request(call(path + "/request.json")) == request


def test_houston_uses_recorded_kva_for_a_variable_power_factor_site():
    module = adapter(HOUSTON)
    day = "2026-04-01"
    index = month(day)
    account = module.hypothetical_defaults("ambit_houston_24_demand", day=day)
    account.update(kva_method="metered_cycle_peaks", interval_power_factor=None, power_factor_source="",
                   monthly_meter_peaks={"2026-04": {"kw": 24, "kva": 29.2}},
                   meter_peak_source="Meter record for the same 15-minute series and dates")
    load = np.full(len(index), 24.)
    bill = calculate_cycle(HOUSTON, index, load, load * 0, account)
    assert bill["metrics"]["billed_demand"] == 29.2 and "interval_power_factor" not in bill["metrics"]
    assert bill["next_state"]["prior_ncp"][-1] == 29.2
    for bad in [{}, {"kw": 23, "kva": 29.2}, {"kw": 24, "kva": 23}, {"kw": 24, "kva": 700}]:
        account["monthly_meter_peaks"]["2026-04"] = bad
        with pytest.raises(ValueError, match="recorded peak"):
            calculate_cycle(HOUSTON, index, load, load * 0, account)


@pytest.mark.parametrize("utility,stem", OFFERS)
def test_spring_dst_gap_duplicate_and_wrong_timezone(utility, stem):
    module = adapter(utility)
    day = "2026-03-01"
    account = module.hypothetical_defaults(stem + "_24_demand", day=day)
    index = month(day)
    assert len(index) == 2972
    module.validate_account(account, index)
    for broken in [index.delete(39), index.insert(20, index[20]), index.tz_convert("UTC")]:
        with pytest.raises(ValueError, match="consecutive"):
            module.validate_account(account, broken)
