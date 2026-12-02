"""CPS RE / demand-metered PL rule and bill benchmarks."""
import cvxpy as cp
import numpy as np
import pandas as pd
import pytest

from src.billing import cps_energy as cps
from src.billing.regional import calculate_cycle
from src.billing.regional_math import BillingMath


def cycle(month):
    start = pd.Timestamp(month + "-01", tz="America/Chicago")
    return pd.date_range(start, start + pd.offsets.MonthBegin(), freq="15min", inclusive="left")


def load(index, kwh, peak=8.):
    # Exact energy, 15-minute maximum and 1/4-hour increments for integer kWh fixtures.
    values = np.zeros(len(index))
    intervals, remaining = divmod(kwh * 4, peak)
    values[:int(intervals)] = peak
    if remaining:
        values[int(intervals)] = remaining
    return values


def setup(code, month):
    return cps.hypothetical_defaults(code, day=month + "-01"), cycle(month)


def bill(a, idx, values, **kwargs):
    return calculate_cycle(cps.UTILITY, idx, values, np.zeros(len(idx)), a, **kwargs)


@pytest.mark.parametrize("code,month,total", [
    ("RE", "2025-01", 104.44), ("RE", "2025-06", 129.79), ("RE", "2026-02", 142.94),
    ("RE", "2026-10", 130.52), ("PL", "2025-01", 351.81), ("PL", "2025-06", 452.19),
    ("PL", "2026-02", 502.53), ("PL", "2026-10", 452.85),
])
def test_independent_monthly_benchmarks(code, month, total):
    a, idx = setup(code, month)
    b = bill(a, idx, load(idx, 4000 if code == "PL" else 1000))
    assert b["total_usd"] == total
    assert not b["is_complete_bill"]
    assert b["rate_evidence_status"] == "verified"
    assert b["metrics"]["base_tariff_sha256"] == cps.BASE_HASHES[code]
    assert b["metrics"]["adjustment_source_sha256"]
    assert cps.BASE_SOURCES[code] in b["rate_sources"]
    assert b["lines"]["service_availability"] == 9.5
    if code == "PL":
        assert b["metrics"]["billing_demand_kw"] == 8
        assert b["metrics"]["first_block_limit_kwh"] == 2200
        assert b["lines"]["energy"] == 236.95


@pytest.mark.parametrize("code,month,kwh,peak", [
    ("RE", "2025-06", 600., 4), ("RE", "2025-10", 1400., 4),
    ("PL", "2025-06", 1600., 5), ("PL", "2025-06", 2400., 8),
    ("PL", "2026-01", 1600., 5), ("PL", "2026-01", 0., 8),
])
def test_symbolic_matches_numeric_components(code, month, kwh, peak):
    a, idx = setup(code, month)
    values = load(idx, kwh, peak)
    numeric = bill(a, idx, values)
    model = BillingMath(idx, convex=True, power_bound=10.)
    power = model.register_power(cp.Variable(len(idx), nonneg=True), values, values)
    model.constraints.append(power == values)
    result = cps.charge_lines(idx, power, cp.Constant(np.zeros(len(idx))), a, math=model)
    problem = cp.Problem(cp.Minimize(sum(result["lines"].values())), model.constraints)
    problem.solve(solver="SCIPY")
    assert problem.status == "optimal"
    for key, expression in result["lines"].items():
        observed = float(getattr(expression, "value", expression))
        assert observed == pytest.approx(numeric["unrounded_lines"][key], abs=1e-7)


@pytest.mark.parametrize("month,expected", [("2025-03", 2972), ("2025-11", 2884),
                                             ("2026-03", 2972), ("2026-11", 2884)])
def test_dst_and_missing_data(month, expected):
    a, idx = setup("RE", month)
    assert len(idx) == expected
    assert bill(a, idx, np.ones(len(idx)))["import_kwh"] == expected / 4
    for broken in (idx.delete(12), idx.insert(12, idx[12]), idx.tz_convert("UTC"), idx[::2]):
        with pytest.raises(ValueError, match="calendar month"):
            cps.validate_account(a, broken)


@pytest.mark.parametrize("month", ["2024-12", "2026-12"])
def test_unsupported_periods(month):
    a, idx = setup("RE", month)
    with pytest.raises(ValueError):
        cps.validate_account(a, idx)


@pytest.mark.parametrize("bad", [
    {"supply": "ERCOT"}, {"export_mode": "net_metering"}, {"opening_credit_usd": 1},
    {"opening_credit_kwh": 10}, {"voltage_v": 480}, {"cycle_confirmed": False},
    {"cycle_kind": "initial"}, {"bill_date": "2025-06-29"}, {"bill_date": "2026-12-03"}, {"tax_treatment": "complete"},
    {"meter_count": True}, {"account_source": " "}, {"eligibility_confirmed": False},
    {"provisional_assumptions_accepted": True},
])
def test_unsupported_accounts_block(bad):
    a, idx = setup("RE", "2025-06")
    a.update(bad)
    with pytest.raises(ValueError):
        cps.validate_account(a, idx)


@pytest.mark.parametrize("bad", [None, -1, float("inf"), float("nan"), True, "8"])
def test_reject_missing_and_malformed_peaks(bad):
    a, idx = setup("PL", "2025-01")
    del a["summer_peaks_kw"]["2024-06"]
    if bad is not None:
        a["summer_peaks_kw"]["2024-06"] = bad
    with pytest.raises(ValueError, match="summer"):
        cps.validate_state(a, idx)


def test_summer_reset_and_rolling_ratchet():
    a, idx = setup("PL", "2025-05")
    a["summer_peaks_kw"]["2024-07"] = 20
    first = bill(a, idx, load(idx, 1000))
    assert first["metrics"]["billing_demand_kw"] == 16
    state = first["next_state"]
    for month, peak in ((6, 6), (7, 10), (8, 7), (9, 6), (10, 6)):
        # Retain the initial user's evidence as the worker does across a study.
        start, end = cps._dates(f"2025-{month:02}")
        idx = cycle(f"2025-{month:02}")
        a.update(billing_month=str(start), bill_date=str(end))
        r = bill(a, idx, load(idx, 1000, peak), state=state)
        state = r["next_state"]
        assert r["metrics"]["billing_demand_kw"] == (8 if month == 10 else peak)
        assert all(key.startswith("2025-") for key in state["summer_peaks_kw"])
    with pytest.raises(ValueError, match="chronological"):
        bill(a, idx, load(idx, 1000), state=state)


def test_minimum_floor_and_unverified_order():
    a, idx = setup("PL", "2025-01")
    a["summer_peaks_kw"]["2024-06"] = 20
    b = bill(a, idx, np.zeros(len(idx)))
    assert b["metrics"]["standard_minimum_usd"] == b["total_usd"] == 57.35
    assert b["lines"]["minimum_bill_adjustment"] == 47.85
    with pytest.raises(ValueError, match="minimum bill treatment"):
        bill(a, idx, load(idx, 2))
    values = load(idx, 2)
    model = BillingMath(idx, convex=True, power_bound=8.)
    g = model.register_power(cp.Variable(len(idx), nonneg=True), values, values)
    model.constraints.append(g == values)
    terms = cps.charge_lines(idx, g, cp.Constant(np.zeros(len(idx))), a, math=model)
    optimization = cp.Problem(cp.Minimize(sum(terms["lines"].values())), model.constraints)
    optimization.solve(solver="SCIPY")
    assert optimization.status == "infeasible"


def test_tariff_energy_and_capacity_boundaries():
    a, idx = setup("PL", "2025-06")
    for kwh, cost in ((1600, 125.072), (1601, 125.1081)):
        b = bill(a, idx, load(idx, kwh, 5))
        assert b["unrounded_lines"]["energy"] == pytest.approx(cost)
        assert b["metrics"]["first_block_limit_kwh"] == 1600
    for kwh, cost in ((600, 0), (601, .0215)):
        b = bill(a, idx, load(idx, kwh, 3))
        assert b["unrounded_lines"]["peak_capacity"] == pytest.approx(cost)
    for peak, block in ((4.75, 1600.), (5., 1600.), (5.25, 1650.)):
        assert bill(a, idx, load(idx, 1800, peak))["metrics"]["first_block_limit_kwh"] == block


def test_later_bill_date_keeps_cps_assigned_summer_month():
    a, idx = setup("RE", "2025-09")
    before = bill(a, idx, load(idx, 1000))
    a["bill_date"] = "2025-10-03"
    later = bill(a, idx, load(idx, 1000))
    assert later["metrics"]["bill_date"] == "2025-10-03"
    assert later["metrics"]["billing_month"] == "2025-09-01"
    assert later["lines"] == before["lines"]


def test_export_credit_equipment_and_meter_limits():
    a, idx = setup("RE", "2025-06")
    eq = dict(pv=True, pv_ac_kw=20, battery=True, battery_kw=5,
              renewable_only_charging=True, no_battery_export=True)
    cps.validate_account(a, idx, eq)
    for bad in (dict(pv_ac_kw=20.01), dict(pv_ac_kw=float("nan")), dict(pv_ac_kw=True),
                dict(pv=False), dict(renewable_only_charging=False), dict(no_battery_export=False)):
        with pytest.raises(ValueError):
            cps.validate_account(a, idx, {**eq, **bad})
    for bad in (dict(battery_interconnection_confirmed=False), dict(der_activation_date="2025-06-02"),
                dict(der_eligibility_source=""), dict(der_ordinary_service_confirmed=False)):
        with pytest.raises(ValueError):
            cps.validate_account({**a, **bad}, idx, eq)
    with pytest.raises(ValueError):
        calculate_cycle(cps.UTILITY, idx, np.ones(len(idx)), np.ones(len(idx)), a)
    with pytest.raises(ValueError):
        bill(a, idx, np.zeros(len(idx)), state={"credit_kwh": 1})
    comm, _ = setup("PL", "2025-06")
    with pytest.raises(ValueError, match="grid-only"):
        cps.validate_account(comm, idx, eq)
    with pytest.raises(ValueError, match="demand meter"):
        cps.validate_account({**comm, "demand_meter_confirmed": False}, idx)
    for k in ("export_enabled", "grid_charging"):
        flags = dict(export_enabled=False, grid_charging=False)
        flags[k] = True
        with pytest.raises(ValueError):
            cps.validate_dispatch_inputs(a, np.ones(len(idx)), **flags)


def test_catalog_and_unconfirmed_account():
    plans = {r["id"]: r for r in cps.catalog()}
    assert set(plans) == {"RE", "PL"}
    assert plans["PL"]["equipment_modes"] == ["grid_only"]
    for code in plans:
        assert plans[code]["coverage"] == [{"start": "2025-01-01", "end": "2026-11-30"}]
        a = cps.defaults(code)
        with pytest.raises(ValueError):
            cps.validate_account(a, cycle(a["billing_month"][:7]))
