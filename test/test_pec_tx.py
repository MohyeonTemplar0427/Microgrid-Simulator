"""PEC calendar tariffs, historical class review and fixed grid-only billing."""
import cvxpy as cp
import numpy as np
import pandas as pd
import pytest

from src.billing import pec_tx as pec
from src.billing.regional import calculate_cycle
from src.billing.regional_math import BillingMath
from src.dispatch.regional import optimize_cycle


def case(code=pec.RES, month="2025-03", **overrides):
    first = pd.Timestamp(month + "-01", tz="America/Chicago")
    idx = pd.date_range(first, first + pd.offsets.MonthBegin(), freq="15min", inclusive="left")
    return {**pec.hypothetical_defaults(code, day=str(first.date())), **overrides}, idx


def bill(a, idx, meter, *, state=None):
    return calculate_cycle(pec.UTILITY, idx, meter, np.zeros(len(idx)), a, state=state)


@pytest.mark.parametrize("month,code,fixed,delivery,base,tcos", [
    ("2025-02", "RFR", 22.50, 28.41, 58.50, 23.64),
    ("2025-03", "RFR", 32.50, 22.55, 61.90, 23.64),
    ("2025-02", "SP1", 37.50, 21.98, 58.50, 23.64),
    ("2025-03", "SP1", 37.50, 7.85, 61.90, 23.64),
    ("2025-06", "RFR", 32.50, 22.55, 61.90, 13.91),
    ("2025-10", "SP1", 37.50, 7.85, 61.90, 19.93),
    ("2026-02", "SP1", 37.50, 7.85, 61.90, 19.93),
    ("2026-03", "RFR", 32.50, 22.55, 65.90, 19.93),
    ("2026-03", "SP1", 37.50, 7.85, 65.90, 19.93),
    ("2025-02", "SP3", 37.50, 21.98, 58.50, 23.64),
    ("2025-03", "SP3", 57.50, 26.51, 61.90, 23.64),
    ("2026-03", "SP3", 57.50, 26.51, 65.90, 19.93),
    ("2026-10", "RFR", 32.50, 22.55, 65.90, 20.69),
])
def test_independently_rebilled_1000_kwh(month, code, fixed, delivery, base, tcos):
    a, idx = case(code, month)
    meter = np.zeros(len(idx))
    meter[:1000] = 4
    result = bill(a, idx, meter)
    lines = result["lines"]
    assert (lines["service_availability"], lines["delivery"], lines["flat_base_power"], lines["tcos"]) == (
        fixed, delivery, base, tcos)
    assert result["total_usd"] == pytest.approx(fixed + delivery + base + tcos)
    assert not result["is_complete_bill"] and result["excluded_components"] == list(pec.EXCLUSIONS)
    assert len(set(result["rate_sources"])) >= 3 and result["metrics"]["assignment_source"] == a["assignment_source"]


@pytest.mark.parametrize("code,year,before,after", [
    ("RFR", 2025, 160.70, 167.62), ("SP1", 2025, 167.66, 154.25),
    ("SP3", 2025, 167.66, 197.57), ("SP3", 2026, 192.92, 197.92),
    ("RFR", 2026, 162.97, 167.97), ("SP1", 2026, 149.60, 154.60),
])
def test_march_change_at_1250_kwh_with_posted_line_rounding(code, year, before, after):
    for month, expected in (("02", before), ("03", after)):
        a, idx = case(code, f"{year}-{month}")
        meter = np.zeros(len(idx))
        meter[:1250] = 4.
        r = bill(a, idx, meter)
        assert r["total_usd"] == expected
        if year == 2025 and month == "02":
            assert r["lines"]["flat_base_power"] == 73.13 and r["lines"]["tcos"] == 29.56


@pytest.mark.parametrize("paper,bank,amount", [(False, False, 32.50), (True, False, 31.50),
                                               (False, True, 31.00), (True, True, 30.00)])
def test_residential_fixed_charge_and_bank_paperless_credits_at_zero_usage(paper, bank, amount):
    a, idx = case(ebilling_credit=paper, edraft_credit=bank)
    r = bill(a, idx, np.zeros(len(idx)))
    assert (r["lines"]["ebilling_credit"], r["lines"]["edraft_credit"]) == (-float(paper), -1.50 * bank)
    assert r["total_usd"] == amount
    assert r["next_state"] == {}


@pytest.mark.parametrize("code", ["RFR", "SP1", "SP3"])
def test_symbolic_fixed_meter_equals_numeric_lines_and_state(code):
    a, idx = case(code, "2025-02")
    meter = np.zeros(len(idx))
    meter[:1000] = 4
    result = bill(a, idx, meter)
    model = BillingMath(idx, convex=True, power_bound=5)
    power = model.register_power(cp.Variable(len(idx), nonneg=True), meter, meter)
    exported = cp.Variable(len(idx), nonneg=True)
    expr = pec.charge_lines(idx, power, exported, a, math=model)
    problem = cp.Problem(cp.Minimize(sum(expr["lines"].values())), model.constraints)
    problem.solve(solver="SCIPY")
    assert problem.status == "optimal" and problem.value == pytest.approx(result["unrounded_total_usd"])
    assert expr["lines"] == result["unrounded_lines"] and expr["next_state"] == result["next_state"]
    assert np.array_equal(power.value, meter) and np.max(np.abs(exported.value)) == 0
    loose = model.register_power(cp.Variable(len(idx)), meter, meter + 1)
    with pytest.raises(ValueError, match="fixed metered"):
        pec.charge_lines(idx, loose, exported, a, math=model)


@pytest.mark.parametrize("month,count", [("2025-03", 2972), ("2025-11", 2884),
                                         ("2026-03", 2972), ("2026-11", 2884)])
def test_complete_clock_and_dst_folds(month, count):
    a, idx = case("SP1", month)
    assert len(idx) == count
    meter = np.ones(len(idx))
    if month.endswith("11"):
        ambiguous = idx.strftime("%d %H") == "01 01" if month.startswith("2026") else idx.strftime("%d %H") == "02 01"
        assert ambiguous.sum() == 8
        meter[ambiguous] = [5] * 4 + [9] * 4
    r = bill(a, idx, meter)
    assert r["metrics"]["current_peak_kw"] == (9 if month.endswith("11") else 1)
    assert r["import_kwh"] == meter.sum() / 4
    for bad in (idx.delete(4), idx.insert(4, idx[4]), idx[1:], idx.tz_convert("UTC")):
        with pytest.raises(ValueError, match="calendar month"):
            pec.validate_account(a, bad)
    with pytest.raises(ValueError, match="finite"):
        bill(a, idx, np.full(len(idx), np.nan))


def test_service_date_used_even_when_bill_issued_after_rate_change():
    a, idx = case("RFR", "2025-02", bill_date="2025-03-04")
    r = bill(a, idx, np.ones(len(idx)))
    assert r["metrics"]["rate_month"] == "2025-02" and r["lines"]["service_availability"] == 22.50


@pytest.mark.parametrize("month,date", [("2024-12", "2025-01-02"), ("2025-02", "2025-02-27"),
                                        ("2026-11", "2026-12-03"), ("2026-12", "2026-12-31")])
def test_service_and_bill_date_limits(month, date):
    a, idx = case(month=month, bill_date=date)
    with pytest.raises(ValueError):
        pec.validate_account(a, idx)


@pytest.mark.parametrize("code", ["SP1", "SP3"])
def test_small_power_hourly_demand_and_discretionary_50_kw_review(code):
    a, idx = case(code)
    meter = np.zeros(len(idx))
    # One 100 kW quarter with three zero quarters is a 25 kW hourly demand.
    meter[0] = 100
    r = bill(a, idx, meter)
    assert r["metrics"]["current_peak_kw"] == 25 and r["metrics"]["retained_class_source"] is None
    meter[:4] = [25, 100, 50, 25]
    with pytest.raises(ValueError, match="continued Small Power assignment for 2025-03"):
        bill(a, idx, meter)
    a["retained_class_sources"]["2025-03"] = f"PEC confirms retained {code} for March."
    r = bill(a, idx, meter)
    assert r["metrics"]["rolling_average_kw"] == pytest.approx((sum(a["opening_hourly_peaks_kw"].values()) + 50) / 12)
    assert r["metrics"]["retained_class_source"] == a["retained_class_sources"]["2025-03"]
    assert r["next_state"]["monthly_hourly_peaks_kw"]["2025-03"] == 50


def test_sp1_rolls_history_requires_fresh_decision_and_ages_out_peak():
    a, idx = case("SP1", "2025-01")
    a["opening_hourly_peaks_kw"]["2024-02"] = 57
    with pytest.raises(ValueError, match="continued Small Power assignment"):
        bill(a, idx, np.ones(len(idx)))
    a["retained_class_sources"] = {"2025-01":"PEC January assignment after the earlier peak."}
    state = bill(a, idx, np.ones(len(idx)))["next_state"]
    feb, idx2 = case("SP1", "2025-02")
    feb["opening_hourly_peaks_kw"] = {}  # Continuous studies must rely on the preceding cycle's actual history.
    assert bill(feb, idx2, np.ones(len(idx2)), state=state)["metrics"]["rolling_average_kw"] == pytest.approx(62 / 12)
    meter = np.ones(len(idx2))
    meter[4:8] = 50
    feb["retained_class_sources"] = {"2025-02":"PEC retained SP1 in February."}
    state = bill(feb, idx2, meter, state=state)["next_state"]
    mar, idx3 = case("SP1")
    mar["retained_class_sources"] = feb["retained_class_sources"]
    with pytest.raises(ValueError, match="continued Small Power assignment for 2025-03"):
        bill(mar, idx3, np.ones(len(idx3)), state=state)


def test_cross_cycle_decimal_peak_just_below_threshold_survives_json():
    import json

    a, idx = case("SP1", "2025-01")
    meter = np.zeros(len(idx))
    meter[:4] = [49.99999999999999, 50, 50, 50]
    state = json.loads(json.dumps(bill(a, idx, meter)["next_state"]))
    assert state["exact_hourly_peaks_kw"]["2025-01"] == "49.9999999999999975"
    feb, idx2 = case("SP1", "2025-02")
    assert bill(feb, idx2, np.zeros(len(idx2)), state=state)["metrics"]["retained_class_source"] is None
    state["exact_hourly_peaks_kw"]["2025-01"] = "30"
    with pytest.raises(ValueError, match="does not match"):
        bill(feb, idx2, np.zeros(len(idx2)), state=state)


@pytest.mark.parametrize("current,ok", [(49.99, True), (50, False), (50.001, False)])
@pytest.mark.parametrize("code", ["SP1", "SP3"])
def test_small_power_average_threshold_is_strict_even_with_retention(code, current, ok):
    a, idx = case(code)
    a["opening_hourly_peaks_kw"] = dict.fromkeys(a["opening_hourly_peaks_kw"], 50)
    a["retained_class_sources"] = {"2025-03":"Documented PEC decision."}
    if ok:
        assert bill(a, idx, np.full(len(idx), current))["metrics"]["rolling_average_kw"] < 50
    else:
        with pytest.raises(ValueError, match="average of maximum hourly demands below 50"):
            bill(a, idx, np.full(len(idx), current))


@pytest.mark.parametrize("change", [
    {"large_power_start_date": "2024-11-01", "return_average_kw": 50},
    {"return_source": ""}, {"small_power_return_date":"2025-03-02"}, {"large_power_start_date":"2025-04-01"},
    {"sp1_class_record":"large_power"}, {"sp1_class_record":"continuously_small_power"},
])
def test_reclassification_requires_explicit_utility_return(change):
    a, idx = case("SP1", sp1_class_record="returned_to_small_power", large_power_start_date="2024-10-01",
                  small_power_return_date="2025-03-01", return_average_kw=40,
                  return_source="PEC March 1 early return notice based on recorded rolling average.")
    assert bill(a, idx, np.zeros(len(idx)))["metrics"]["return_average_kw"] == 40
    with pytest.raises(ValueError):
        pec.validate_account({**a, **change}, idx)


@pytest.mark.parametrize("change", [
    {"phase": "three"}, {"voltage_v": True}, {"premises_use":"short_term_rental"}, {"assignment_source":" "},
    {"supply":"ERCOT"}, {"meter_count":2}, {"export_mode":"net_metering"}, {"tax_treatment":"exempt"},
    {"assignment_from":"2025-03-02"}, {"assignment_through":"2025-03-30"}, {"cycle_kind":"initial"},
    {"billing_credits_confirmed":False}, {"subtotal_scope_confirmed":False}, {"rate_evidence_mode":"provisional"}, {"opening_credit_kwh":0.01},
])
def test_account_exclusions(change):
    a, idx = case(**change)
    with pytest.raises(ValueError):
        pec.validate_account(a, idx)


def test_actual_account_and_independent_history_required():
    a, idx = case("SP1")
    with pytest.raises(ValueError):
        pec.validate_account(pec.defaults("SP1"), idx)
    for change in ({"history_source":""}, {"meter_hours_confirmed":False}, {"edraft_credit":True},
                   {"ebilling_credit":True}, {"premises_use":"private_dwelling"}):
        with pytest.raises(ValueError):
            pec.validate_account({**a, **change}, idx)
    for bad in ({}, {**a["opening_hourly_peaks_kw"], "2024-03":2}, dict.fromkeys(a["opening_hourly_peaks_kw"], True),
                dict.fromkeys(a["opening_hourly_peaks_kw"], np.nan), dict.fromkeys(a["opening_hourly_peaks_kw"], -1)):
        with pytest.raises(ValueError):
            bill({**a, "opening_hourly_peaks_kw":bad}, idx, np.ones(len(idx)))
    state = bill(a, idx, np.ones(len(idx)))["next_state"]
    with pytest.raises(ValueError, match="preceding month"):
        bill(a, idx, np.ones(len(idx)), state=state)
    with pytest.raises(ValueError, match="preceding month"):
        bill(a, idx, np.ones(len(idx)), state={"bank":1})
    a, idx = case()
    with pytest.raises(ValueError, match="bank"):
        bill(a, idx, np.ones(len(idx)), state={"credit_usd":1})


def test_grid_only_at_meter_dispatch_and_equipment_entry_points():
    a, idx = case("SP1")
    meter = np.ones(len(idx))
    for equipment in ({"pv":True}, {"pv_dc_kw":1}, {"battery_kw":1}, {"battery_kwh":4}):
        with pytest.raises(ValueError, match="grid-only"):
            pec.validate_account(a, idx, equipment)
    with pytest.raises(ValueError, match="zero exports"):
        calculate_cycle(pec.UTILITY, idx, meter, meter * .001, a)
    df = pd.DataFrame(dict(timestamp=idx, native_load_kw=meter, pv_available_kw=np.zeros(len(idx))))
    for opts in ({"export_enabled": True}, {"grid_charging":True}):
        with pytest.raises(ValueError, match="grid-only"):
            optimize_cycle(df, pec.UTILITY, a, **opts)
    with pytest.raises(ValueError, match="grid-only"):
        optimize_cycle(df, pec.UTILITY, a, equipment={"battery":True, "battery_kw":0})
    with pytest.raises(ValueError, match="grid-only"):
        optimize_cycle(df.assign(pv_available_kw=meter), pec.UTILITY, a, equipment={"pv":False, "battery":False})


@pytest.mark.parametrize("change", [{"voltage_v": 240}, {"phase": "single"}, {"tariff": "SP1"}])
def test_three_phase_requires_documented_480v_account(change):
    a, idx = case("SP3")
    assert (a["phase"], a["voltage_v"]) == ("three", 480)
    with pytest.raises(ValueError, match="phase and voltage"):
        pec.validate_account({**a, **change}, idx)
