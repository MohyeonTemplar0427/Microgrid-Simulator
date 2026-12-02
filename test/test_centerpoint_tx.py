"""Houston REP enrollment, billed kVA, local calendar and study boundaries."""
from copy import deepcopy
from io import BytesIO
from zipfile import ZipFile
import json

import cvxpy as cp
import numpy as np
import pandas as pd
import pytest

from src.billing import centerpoint_tx as model
from src.billing.regional import calculate_cycle
from src.billing.regional_math import BillingMath
from src.local_web.regional_study import prepare
from test_local_web import service, wait_for_study
from test_regional_study import browser_request
from tools.run_regional_validation import case_request

AMB = "ambit_tsc24_20250510_cnp"
RES = "fourchange_onerta24maa_c"
UTIL = model.UTILITY


def month(first):
    start = pd.Timestamp(first, tz="America/Chicago")
    return pd.date_range(start, start + pd.offsets.MonthBegin(), freq="15min", inclusive="left")


def bill(a, idx, power):
    return calculate_cycle(UTIL, idx, power, np.zeros(len(idx)), a)


@pytest.mark.parametrize("first,length", [("2025-11-01", 2884), ("2026-03-01", 2972)])
def test_dst_and_meter_data(first, length):
    idx = month(first)
    a = model.hypothetical_defaults(RES, day=first)
    assert len(idx) == length
    model.validate_account(a, idx)
    for wrong in [idx.delete(11), idx.insert(2, idx[2]), idx.tz_convert("America/New_York"), idx[1:]]:
        with pytest.raises(ValueError, match="consecutive"):
            model.validate_account(a, wrong)
    for invalid in [float("nan"), -1, float("inf")]:
        with pytest.raises(ValueError):
            bill(a, idx, np.full(len(idx), invalid))


@pytest.mark.parametrize(
    "d", ["2024-12-01", "2025-02-01", "2025-04-01", "2025-09-01", "2025-12-01", "2026-02-01", "2026-11-01"]
)
def test_unverified_periods_fail_closed(d):
    with pytest.raises(ValueError):
        model.validate_account(model.hypothetical_defaults(RES, day=d), month(d))


@pytest.mark.parametrize("usage,expected", [(1249.99, 9.99), (1250.0, 0.0), (1250.01, 0.0)])
def test_ambit_known_import_fee_and_symbolic_parity(usage, expected):
    idx = month("2025-06-01")
    a = model.hypothetical_defaults(AMB, day="2025-06-01")
    imports = np.zeros(len(idx))
    imports[:624] = 8.0
    imports[624:626] = np.round((usage - 1248) * 2, 2)
    b = bill(a, idx, imports)
    assert b["unrounded_lines"]["rep_low_usage_fee"] == expected
    assert b["unrounded_lines"]["rep_energy"] == pytest.approx(usage * 0.115)
    assert sum(v for k, v in b["unrounded_lines"].items() if k.startswith("centerpoint_")) == pytest.approx(
        4.96 + usage * 0.035603
    )
    assert b["next_state"] == {} and not b["is_complete_bill"]
    assert b["metrics"]["centerpoint_schedule"] == "secondary_le_10_kva"
    symbolic = model.charge_lines(
        idx,
        cp.Constant(imports),
        cp.Constant(np.zeros(len(idx))),
        a,
        math=BillingMath(idx, convex=True, power_bound=10.0),
    )
    assert {k: float(getattr(v, "value", v)) for k, v in symbolic["lines"].items()} == pytest.approx(
        b["unrounded_lines"]
    )


@pytest.mark.parametrize(
    "bad",
    [
        {"kva_records": {}},
        {"kva_records": {"2025-05": {"current_peak_kva": 9.0, "prior_11_max_kva": 9.0}}},
        {"kva_records": {"2025-06": {"current_peak_kw": 9.0, "prior_11_max_kw": 8.0}}},
        {"kva_records": {"2025-06": {"current_peak_kva": 10.01, "prior_11_max_kva": 8.0}}},
        {"kva_records": {"2025-06": {"current_peak_kva": 7.0, "prior_11_max_kva": 10.01}}},
        {"kva_records": {"2025-06": {"current_peak_kva": 8.0, "prior_11_max_kva": float("nan")}}},
        {"minimum_interval_pf": None},
        {"minimum_interval_pf": True},
        {"minimum_interval_pf": 1.01},
        {"kva_source": ""},
        {"eligibility_confirmed": False},
        {"scheduled_read_confirmed": False},
        {"retail_enrollment_confirmed": False},
        {"supply": "Oncor"},
        {"tariff": "ambit_tsc24_20250510_le10"},
        {"export_mode": "net_metering"},
        {"contract_end": "2025-06-29"},
        {"opening_credit_usd": 1},
        {"tax_treatment": "complete_bill"},
        {"voltage": "primary"},
        {"meter_count": 2},
    ],
)
def test_eligibility_requires_independent_complete_evidence(bad):
    idx = month("2025-06-01")
    a = model.hypothetical_defaults(AMB, day="2025-06-01")
    with pytest.raises(ValueError):
        bill({**a, **bad}, idx, np.ones(len(idx)))


def test_apparent_demand_boundary_and_history():
    idx = month("2025-06-01")
    a = model.hypothetical_defaults(AMB, day="2025-06-01")
    a.update(
        kva_records={"2025-06": {"current_peak_kva": 10.0, "prior_11_max_kva": 10.0}}, minimum_interval_pf=0.8
    )
    bill(a, idx, np.full(len(idx), 8.0))
    with pytest.raises(ValueError, match="apparent"):
        bill(a, idx, np.full(len(idx), 8.01))
    a["kva_records"]["2025-05"] = {"current_peak_kva": 11.0, "prior_11_max_kva": 6.0}
    with pytest.raises(ValueError, match="preceding"):
        model.validate_account(a, idx)


def test_counter_and_equipment_boundaries():
    idx = month("2025-06-01")
    a = model.hypothetical_defaults(RES, day="2025-06-01")
    with pytest.raises(ValueError, match="inactivity"):
        bill(a, idx, np.zeros(len(idx)))
    with pytest.raises(ValueError, match="require zero export"):
        calculate_cycle(UTIL, idx, np.ones(len(idx)), np.ones(len(idx)), a)
    with pytest.raises(ValueError, match="carry"):
        calculate_cycle(UTIL, idx, np.ones(len(idx)), np.zeros(len(idx)), a, state={"credit": 0})
    with pytest.raises(ValueError, match="DER"):
        model.validate_account(a, idx, {"pv": True})
    n = model.hypothetical_defaults("nec_houston_res", day="2025-06-01")
    for changes in [
        {"der_activation_date": "2025-06-02"},
        {"der_ordinary_service_confirmed": False},
        {"der_eligibility_source": ""},
    ]:
        with pytest.raises(ValueError):
            model.validate_account({**n, **changes}, idx, {"pv": True})
    with pytest.raises(ValueError):
        model.validate_account(n, idx, {"pv": True, "battery": True, "renewable_only_charging": False})
    b = bill(n, idx, np.ones(len(idx)))
    later = bill({**n, "bill_date": "2025-07-01"}, idx, np.ones(len(idx)))
    assert (b["metrics"]["rep_usd_per_kwh"], later["metrics"]["rep_usd_per_kwh"]) == (0.1022, 0.1032)
    assert {k: v for k, v in b["lines"].items() if k.startswith("centerpoint_")} == {
        k: v for k, v in later["lines"].items() if k.startswith("centerpoint_")
    }


def test_browser_account_separation_and_eligibility():
    r = case_request(UTIL, "commercial", "monthly", plan=AMB)
    assert browser_request(r) == {**r, "name": "Untitled study"}
    ident = r["regional_account"]
    assert (
        ident["grid_operator"] == "ERCOT"
        and ident["retail_supplier"] == "Ambit Texas, LLC"
        and ident["wholesale_pricing_location"] is None
    )
    for changes in [
        {"retail_supplier": "oncor_texas"},
        {"wholesale_pricing_location": {"zone": "HOUSTON"}},
        {"grid_operator": "PJM"},
    ]:
        with pytest.raises(ValueError):
            prepare({**r, "regional_account": {**ident, **changes}})
    for changes in [
        {"carbon": {"source": "electricity_maps", "region": "US-MIDA-PJM"}},
        {"tariff_comparisons": [RES]},
    ]:
        with pytest.raises(ValueError):
            prepare({**r, **changes})
    bad = deepcopy(r)
    bad["billing_cycles"][0]["account_overrides"] = {"kva_records": {}}
    with pytest.raises(ValueError, match="overrides"):
        prepare(bad)
    with pytest.raises(ValueError, match="Full-year"):
        case_request(UTIL, "residential", "annual", plan=RES)


def test_queued_houston_study_saved_settings_and_tables(service):
    _, call, headers = service
    req = browser_request(case_request(UTIL, "commercial", "monthly", plan=AMB))
    base = "/api/studies/" + call("/api/v1/regional/studies", req, headers)["id"]
    study = wait_for_study(call, base.split("/")[-1])
    assert study["status"] == "completed", study.get("error")
    result = study["result"]
    detail = result["billing"]["grid_only"][0]
    assert detail["metrics"]["current_peak_kva"] == 8 and detail["metrics"]["scheduled_read"] == req["end_date"]
    assert not detail["is_complete_bill"] and result["ac_validation"]["all_intervals_feasible"]
    with ZipFile(BytesIO(call(base + "/tables.zip"))) as tables:
        assert json.loads(tables.read("result-manifest.json")) == result
        for table in result["tables"]:
            name = table["id"] + ".csv"
            assert tables.read(name) == call(base + "/tables/" + name)
    call(base + "/save", {"name": "CenterPoint small-secondary acceptance"}, headers)
    assert call(base)["saved"] and browser_request(call(base + "/request.json")) == req
