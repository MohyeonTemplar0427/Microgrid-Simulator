"""CoServ bundled billing, member classes, demand boundaries and meter dates."""
import cvxpy as cp
import numpy as np
import pandas as pd
import pytest

from src.billing import coserv_tx as coserv
from src.billing.regional import calculate_cycle
from src.billing.regional_math import BillingMath
from src.dispatch.regional import optimize_cycle


def case(code="RES", month="2025-11", **overrides):
    first = pd.Timestamp(month + "-01", tz="America/Chicago")
    grid = pd.date_range(first, first + pd.offsets.MonthBegin(), freq="15min", inclusive="left")
    a = coserv.hypothetical_defaults(code, day=first.date().isoformat())
    return {**a, **overrides}, grid


def meter_for_kwh(grid, kwh):
    meter = np.zeros(len(grid))
    meter[:kwh] = 4  # Exactly 1 kWh in each loaded quarter.
    return meter


def bill(a, grid, meter):
    return calculate_cycle(coserv.UTILITY, grid, meter, np.zeros(len(grid)), a)


@pytest.mark.parametrize("code,month,fixed,base,pcrf,scrf", [
    ("RES", "2025-01", 10, 127.40, -10, 4.90), ("COM", "2025-01", 25, 136.94, -10, 4.90),
    ("RES", "2025-11", 15, 123.28, -15, 4.90), ("COM", "2025-11", 30, 133.52, -15, 4.90),
    ("RES", "2026-03", 15, 123.28, -15, 4.50), ("COM", "2026-03", 30, 133.52, -15, 4.50),
    ("RES", "2026-11", 15, 123.28, -13, 4.50), ("COM", "2026-11", 30, 133.52, -13, 4.50),
])
def test_1000_kwh_posted_subtotal(code, month, fixed, base, pcrf, scrf):
    a, grid = case(code, month)
    result = bill(a, grid, meter_for_kwh(grid, 1000))
    assert result["lines"] == dict(customer_charge=fixed, base_energy=base, pcrf=pcrf, scrf=scrf)
    assert result["total_usd"] == pytest.approx(fixed + base + pcrf + scrf)
    assert result["excluded_components"] == list(coserv.EXCLUSIONS)
    assert result["is_complete_bill"] is False and result["rate_evidence_status"] == "verified"
    assert result["rate_sources"] and result["rate_assumptions"] == []
    assert result["next_state"] == {}


def test_published_983_kwh_posted_determinants_keep_one_cent_discrepancy_visible():
    # CoServ's December 2025 sample prints $121.18 for the base energy line.
    # Its printed 983 kWh at $0.123281/kWh gives $121.19 under the study's cent convention.
    account, grid = case("RES", "2025-11", billing_month="2025-12-01", bill_date="2025-12-04")
    result = bill(account, grid, meter_for_kwh(grid, 983))
    assert result["lines"] == dict(customer_charge=15, base_energy=121.19, pcrf=-14.75, scrf=4.82)
    assert result["total_usd"] == 126.26


def test_company_billing_month_selects_factors_for_earlier_service():
    same, grid = case("COM", "2026-09")
    following = {**same, "bill_date": "2026-10-03", "billing_month": "2026-10-01"}
    readings = meter_for_kwh(grid, 1000)
    assert bill(same, grid, readings)["lines"]["pcrf"] == -10
    result = bill(following, grid, readings)
    assert result["lines"]["pcrf"] == -13
    assert (result["metrics"]["service_month"], result["metrics"]["rate_month"]) == ("2026-09", "2026-10")
    with pytest.raises(ValueError, match="billing month"):
        bill({**following, "billing_month": "2026-09-01"}, grid, readings)


def test_catalog_separates_covered_billing_dates_from_full_service_months():
    plan = coserv.catalog()[0]
    for month in pd.period_range("2025-01", "2026-12", freq="M"):
        first, last = month.start_time.date(), month.end_time.date()
        covered = str(month) in coserv.MONTHS
        for key, day, expected in (
            ("bill_date_coverage", first, covered and first <= coserv.VERIFIED_THROUGH),
            ("bill_date_coverage", last, covered and last <= coserv.VERIFIED_THROUGH),
            ("coverage", first, covered and last <= coserv.VERIFIED_THROUGH),
        ):
            assert any(w["start"] <= day.isoformat() <= w["end"] for w in plan[key]) == expected
        if not covered and last <= coserv.VERIFIED_THROUGH:
            a, grid = case("RES", str(month))
            with pytest.raises(ValueError):
                bill(a, grid, np.zeros(len(grid)))


@pytest.mark.parametrize("month,issued", [("2025-10", "2025-11-02"), ("2026-11", "2026-12-01")])
def test_unverified_cross_base_transition_rejected(month, issued):
    a, grid = case("RES", month, bill_date=issued, billing_month=issued[:7]+"-01")
    with pytest.raises(ValueError):
        bill(a, grid, np.ones(len(grid)))


@pytest.mark.parametrize("code,customer", [("RES", 15), ("COM", 30)])
def test_zero_load_returns_full_customer_minimum(code, customer):
    a, grid = case(code)
    assert bill(a, grid, np.zeros(len(grid)))["total_usd"] == customer


@pytest.mark.parametrize("phase,volts", [("single", 240), ("three", 480)])
@pytest.mark.parametrize("code", ["RES", "COM"])
def test_documented_standard_secondary_service(code, phase, volts):
    a, grid = case(code, phase=phase, voltage_v=volts)
    coserv.validate_account(a, grid)
    from src.local_web.electrical_replay import reference_network
    plan = next(p for p in coserv.catalog() if p["id"] == code)
    _, network, _ = reference_network({**a, "customer_class": plan["customer_class"]})
    assert (network is None) == (code == "RES" and phase == "three")
    if code == "RES" and phase == "three":
        assert any("480 V supports billing only" in label for label in plan["limitations"])


def test_commercial_threshold_is_strict_and_is_not_a_demand_charge():
    a, grid = case("COM")
    meter = np.ones(len(grid))
    meter[41] = np.nextafter(35., 0.)
    r = bill(a, grid, meter)
    assert r["metrics"]["peak_kw"] == meter[41] and r["metrics"]["demand_interval_minutes"] == 15
    assert r["metrics"]["demand_source"] and r["next_state"] == {}
    assert set(r["lines"]) == {"customer_charge", "base_energy", "pcrf", "scrf"}
    for value in (35., 35.0001):
        meter[41] = value
        with pytest.raises(ValueError, match="below 35"):
            bill(a, grid, meter)
    home, _ = case()
    assert bill(home, grid, meter)["metrics"]["peak_kw"] == meter[41]


@pytest.mark.parametrize("month,count", [("2026-03", 2972), ("2025-11", 2884)])
def test_dst_and_reject_missing_and_duplicate_intervals(month, count):
    a, grid = case("COM", month)
    assert len(grid) == count
    r = bill(a, grid, np.full(count, 4.))
    assert r["import_kwh"] == count
    for damaged in (grid.delete(25), grid.insert(25, grid[25]), grid.tz_convert("UTC")):
        with pytest.raises(ValueError, match="complete calendar month"):
            bill(a, damaged, np.ones(len(damaged)))


@pytest.mark.parametrize("changes", [
    {"assignment_confirmed": False}, {"assignment_source": " "}, {"assignment_from": "2025-11-02"},
    {"assignment_through": "2025-11-29"}, {"scrf_applicable_confirmed": False}, {"scrf_source": ""},
    {"cycle_kind": "initial"}, {"cycle_source": ""}, {"subtotal_scope_confirmed": False},
    {"ordinary_service_confirmed": False}, {"premises_use": "shared_service"}, {"phase": "primary"},
    {"supply": "ERCOT"}, {"meter_count": True}, {"tax_treatment": "tax_exempt"},
    {"export_mode": "net_metering"}, {"opening_credit_usd": 1},
])
def test_proof_and_service_scope(changes):
    a, grid = case("RES", **changes)
    with pytest.raises(ValueError):
        coserv.validate_account(a, grid)


def test_unissued_and_unverified_bills_block_without_advancing_history():
    for month, issued in (("2025-11", "2025-11-20"), ("2026-11", "2027-01-04"), ("2026-12", "2026-12-31")):
        a, grid = case("RES", month, bill_date=issued, billing_month=issued[:7] + "-01")
        with pytest.raises(ValueError, match="completed CoServ"):
            bill(a, grid, np.ones(len(grid)))


@pytest.mark.parametrize("changes", [{"commercial_demand_confirmed": False}, {"demand_source": ""},
                                     {"premises_use": "public_school"}, {"premises_use": "temporary"}])
def test_simulated_commercial_load_alone_does_not_assign_this_schedule(changes):
    a, grid = case("COM", **changes)
    with pytest.raises(ValueError):
        bill(a, grid, np.ones(len(grid)))


@pytest.mark.parametrize("code", ["RES", "COM"])
def test_fixed_symbolic_and_metered_numeric_charge_parity(code):
    a, grid = case(code)
    meter = meter_for_kwh(grid, 983)
    result = bill(a, grid, meter)
    math = BillingMath(grid, convex=True, power_bound=5)
    power = math.register_power(cp.Variable(len(grid)), meter, meter)
    export = cp.Variable(len(grid))
    symbolic = coserv.charge_lines(grid, power, export, a, math=math)
    p = cp.Problem(cp.Minimize(sum(symbolic["lines"].values())), math.constraints)
    p.solve(solver="SCIPY")
    assert p.status == "optimal" and p.value == pytest.approx(result["unrounded_total_usd"])
    assert symbolic["lines"] == result["unrounded_lines"]
    np.testing.assert_array_equal(power.value, meter)
    np.testing.assert_array_equal(export.value, np.zeros(len(grid)))
    loose = math.register_power(cp.Variable(len(grid)), meter, meter + 1)
    with pytest.raises(ValueError, match="fixed metered load"):
        coserv.charge_lines(grid, loose, export, a, math=math)


def test_grid_only_at_billing_and_dispatch_entry_points():
    a, grid = case()
    meter = np.ones(len(grid))
    with pytest.raises(ValueError):
        calculate_cycle(coserv.UTILITY, grid, meter, meter, a)
    with pytest.raises(ValueError):
        calculate_cycle(coserv.UTILITY, grid, meter, np.zeros(len(grid)), a, state={"credit": 1})
    for eq in ({"pv": True}, {"pv_dc_kw": 1}, {"battery": True}, {"battery_kwh": 2}):
        with pytest.raises(ValueError, match="grid-only"):
            coserv.validate_account(a, grid, eq)
    df = pd.DataFrame(dict(timestamp=grid, native_load_kw=meter, pv_available_kw=np.zeros(len(grid))))
    for opts in ({"export_enabled": True}, {"grid_charging": True}, {"equipment": {"battery": True, "battery_kw": 0}}):
        with pytest.raises(ValueError, match="grid-only"):
            optimize_cycle(df, coserv.UTILITY, a, **opts)
    with pytest.raises(ValueError, match="grid-only"):
        optimize_cycle(df.assign(pv_available_kw=1.), coserv.UTILITY, a, equipment={"pv": False})
    for value in (-1., float("nan"), float("inf")):
        with pytest.raises(ValueError):
            coserv.validate_native_load(a, [value])
