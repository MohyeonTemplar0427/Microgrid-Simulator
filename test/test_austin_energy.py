"""Austin municipal billing, dated account eligibility and grid-only safeguards."""
from decimal import Decimal

import cvxpy as cp
import numpy as np
import pandas as pd
import pytest

from src.billing import austin_energy as ae
from src.billing.regional import calculate_cycle
from src.billing.regional_math import BillingMath


def case(code="RES", month="2026-10", **overrides):
    start = pd.Timestamp(month + "-01", tz="America/Chicago")
    idx = pd.date_range(start, start + pd.offsets.MonthBegin(), freq="15min", inclusive="left")
    account = ae.hypothetical_defaults(code, day=str(start.date()))
    return {**account, **overrides}, idx


def meter(idx, kwh):
    values = np.zeros(len(idx))
    whole, partial = divmod(kwh, 2)
    values[:int(whole)] = 8.
    values[int(whole)] = 4 * partial
    return values


def bill(a, idx, kwh):
    return calculate_cycle(ae.UTILITY, idx, meter(idx, kwh), np.zeros(len(idx)), a)


@pytest.mark.parametrize("month,kwh,peak,components,taxes,total", [
    ("2025-01", 2215, 10.17, (36.41, 66.01, 16.43, 29.64, 117.88, -21.86), (2.45, 2.45, 15.28), 264.69),
    ("2025-02", 2619, 7.11, (36.41, 78.05, 19.44, 35.04, 139.38, -25.85), (2.82, 2.82, 17.65), 305.76),
])
def test_puct_filed_sv1_statements(month, kwh, peak, components, taxes, total):
    a, idx = case("SV1", month)
    closing = pd.Timestamp(month + "-12", tz="America/Chicago")
    opening = closing - pd.DateOffset(months=1)
    idx = pd.date_range(opening, closing, freq="15min", inclusive="left")
    a.update(off_calendar_reads_confirmed=True, bill_date=month + ("-16" if month == "2025-01" else "-18"),
             cycle_source="Filed meter reads and print date, PUCT 57900 exhibit 10.")
    # The exhibit supplies monthly meter energy and demand. Construct a profile
    # with those quantities; its interval shape was not published in the docket.
    values = np.zeros(len(idx))
    values[0] = peak
    fill, remainder = divmod(4 * kwh - peak, int(peak))
    values[1:1 + int(fill)] = int(peak)
    values[1 + int(fill)] = remainder
    assert values.max() == peak and values.sum() / 4 == pytest.approx(kwh)
    result = calculate_cycle(ae.UTILITY, idx, values, np.zeros(len(idx)), a)
    lines = result["lines"]
    cbc = sum(Decimal(str(lines[k])) for k in ("customer_assistance", "service_area_lighting", "energy_efficiency"))
    assert (lines["customer"], lines["energy"], float(cbc), lines["regulatory"],
            lines["power_supply_adjustment"], lines["psa_administrative_adjustment"]) == components
    assert (lines["capital_metro_sales_tax"], lines["city_sales_tax"], lines["state_sales_tax"]) == taxes
    assert result["total_usd"] == total
    assert result["metrics"]["taxable_amount_usd"] == pytest.approx(sum(components))
    assert result["metrics"]["prior_summer_average_kw"] == 6
    assert result["metrics"]["service_start"] == str(opening.date())
    assert result["metrics"]["bill_date"] == a["bill_date"]
    assert ae.COMMERCIAL_BILL in result["rate_sources"]
    assert result["is_complete_bill"] and result["excluded_components"] == [] and result["next_state"] == {}


def test_documented_sv1_off_calendar_scope():
    a, _ = case("SV1", "2026-11", bill_date="2026-11-20", off_calendar_reads_confirmed=True)
    first = pd.Timestamp("2026-10-12", tz="America/Chicago")
    idx = pd.date_range(first, first + pd.DateOffset(days=30), freq="15min", inclusive="left")
    assert len(idx) == 30 * 96 + 4
    assert bill(a, idx, 900)["metrics"]["base_schedule"] == "SV1"
    for bad in (idx[:-96], idx[1:], idx.delete(8), idx.insert(8, idx[8])):
        with pytest.raises(ValueError):
            ae.validate_account(a, bad)
    for change in (dict(off_calendar_reads_confirmed=False), dict(tariff="RES"), dict(cycle_kind="initial"),
                   dict(bill_date="2026-11-10"), dict(billing_month="2025-11-01")):
        with pytest.raises(ValueError):
            ae.validate_account({**a, **change}, idx)


def test_residential_utility_example_and_cent_discrepancies():
    a, idx = case()
    result = bill(a, idx, 860)
    lines = result["lines"]
    assert result["total_usd"] == 121.94
    assert result["metrics"]["taxable_amount_usd"] == 120.73
    assert (lines["customer"], lines["energy_tier_1"], lines["energy_tier_2"], lines["regulatory"],
            lines["power_supply_adjustment"], lines["city_sales_tax"]) == (17.35, 14.62, 30.21, 15.47, 33.64, 1.21)
    assert (lines["customer_assistance"], lines["service_area_lighting"], lines["energy_efficiency"]) == (3.57, 2.34, 3.53)
    assert bill(a, idx, 0)["total_usd"] == 17.52


@pytest.mark.parametrize("month,issue,base,admin", [
    ("2025-04", "2025-04-30", "0.05322", "-0.00987"),
    ("2025-04", "2025-05-01", "0.05322", "-0.01204"),
    ("2025-10", "2025-11-01", "0.04118", "0"),
    ("2025-11", "2025-12-01", "0.04118", "-0.00206"),
    ("2026-09", "2026-10-01", "0.03912", "0"),
    ("2026-11", "2026-12-02", "0.03912", "0"),
])
def test_rendered_date_selects_psa_for_entire_cycle(month, issue, base, admin):
    a, idx = case("RES", month, bill_date=issue)
    result = bill(a, idx, 1000)
    assert result["lines"]["power_supply_adjustment"] == float(Decimal(base) * 1000)
    assert result["lines"]["psa_administrative_adjustment"] == float(Decimal(admin) * 1000)
    assert result["metrics"]["rate_month"] == issue[:7]


@pytest.mark.parametrize("kwh,tiered", [
    (300, (14.616, 0, 0, 0)), (301, (14.616, .05395, 0, 0)),
    (900, (14.616, 32.37, 0, 0)), (901, (14.616, 32.37, .07901, 0)),
    (2000, (14.616, 32.37, 86.911, 0)), (2001, (14.616, 32.37, 86.911, .11428)),
])
def test_residential_marginal_tier_boundaries(kwh, tiered):
    a, idx = case()
    result = bill(a, idx, kwh)
    assert [result["unrounded_lines"][f"energy_tier_{i}"] for i in range(1, 5)] == pytest.approx(tiered)


@pytest.mark.parametrize("code,kwh", [("RES", 301), ("RES", 2150), ("SV1", 1025)])
def test_symbolic_fixed_grid_meter_and_numeric_parity(code, kwh):
    a, idx = case(code)
    values = meter(idx, kwh)
    numeric = bill(a, idx, kwh)
    model = BillingMath(idx, convex=True, power_bound=8.)
    power = model.register_power(cp.Variable(len(idx), nonneg=True), values, values)
    result = ae.charge_lines(idx, power, cp.Constant(np.zeros(len(idx))), a, math=model)
    problem = cp.Problem(cp.Minimize(sum(result["lines"].values())), model.constraints + [power == values])
    problem.solve(solver="SCIPY")
    assert problem.status == "optimal"
    assert problem.value == pytest.approx(numeric["unrounded_total_usd"])
    assert result["lines"] == pytest.approx(numeric["unrounded_lines"])
    model = BillingMath(idx, convex=True, power_bound=8.)
    loose = model.register_power(cp.Variable(len(idx)), np.zeros(len(idx)), np.ones(len(idx)))
    with pytest.raises(ValueError, match="fixed metered"):
        ae.charge_lines(idx, loose, cp.Constant(np.zeros(len(idx))), a, math=model)


def test_decimal_meter_aggregation_preserves_half_cent():
    a, idx = case("SV1")
    values = np.zeros(len(idx))
    values[:1000] = 4.4
    zero = np.zeros(len(idx))
    result = calculate_cycle(ae.UTILITY, idx, values, zero, a)
    assert result["lines"]["energy"] == 36.14
    assert result["unrounded_lines"]["energy"] == 36.135
    model = BillingMath(idx, convex=True, power_bound=4.4)
    power = model.register_power(cp.Variable(len(idx)), values, values)
    symbolic = ae.charge_lines(idx, power, cp.Constant(zero), a, math=model)
    assert symbolic["lines"] == result["unrounded_lines"]


@pytest.mark.parametrize("month,count", [("2025-03", 2972), ("2025-11", 2884), ("2026-03", 2972), ("2026-11", 2884)])
def test_dst_missing_data_and_timezone(month, count):
    a, idx = case(month=month)
    assert len(idx) == count
    assert calculate_cycle(ae.UTILITY, idx, np.ones(len(idx)), np.zeros(len(idx)), a)["import_kwh"] == count / 4
    for bad in (idx.delete(4), idx.insert(4, idx[4]), idx[::2], idx.tz_convert("UTC")):
        with pytest.raises(ValueError, match="calendar month"):
            ae.validate_account(a, bad)
    with pytest.raises(ValueError, match="finite"):
        calculate_cycle(ae.UTILITY, idx, np.full(len(idx), np.nan), np.zeros(len(idx)), a)


@pytest.mark.parametrize("overrides", [
    {"locality": "outside"}, {"supply": "ERCOT"}, {"meter_count": True}, {"meter_count": 2},
    {"tax_treatment": "exempt"}, {"tax_profile_confirmed": False}, {"tax_source": " "}, {"voltage_v": 12470},
    {"eligibility_confirmed": False}, {"class_confirmed": False}, {"cycle_confirmed": False},
    {"cycle_kind": "final"}, {"account_source": ""}, {"provisional_assumptions_accepted": True},
    {"opening_credit_usd": 2}, {"export_mode": "net_metering"}, {"bill_date": "2026-10-29"},
])
def test_account_limits(overrides):
    a, idx = case(**overrides)
    with pytest.raises(ValueError):
        ae.validate_account(a, idx)


@pytest.mark.parametrize("month,issue", [("2024-12", "2025-01-05"), ("2026-11", "2026-12-03"),
                                         ("2026-12", "2026-12-31"), ("2027-01", "2027-01-31")])
def test_unverified_periods(month, issue):
    a, idx = case(month=month, bill_date=issue)
    with pytest.raises(ValueError):
        ae.validate_account(a, idx)


def test_sv1_average_prior_summer_and_january_assignment():
    a, idx = case("SV1", "2025-12")
    a["summer_peaks_kw"].update({"2024-06": 15, "2024-07": 8, "2024-08": 7, "2024-09": 9})
    assert bill(a, idx, 1000)["metrics"]["prior_summer_average_kw"] == 9.75
    a["summer_peaks_kw"]["2024-09"] = 10
    with pytest.raises(ValueError, match="strictly below"):
        ae.validate_account(a, idx)
    a["bill_date"] = "2026-01-01"
    with pytest.raises(ValueError, match="annual"):
        ae.validate_account(a, idx)
    a["annual_assignment_sources"]["2026"] = "Utility 2026 assignment notice."
    with pytest.raises(ValueError, match="June–September"):
        ae.validate_account(a, idx)
    a["summer_peaks_kw"].update({f"2025-{m:02d}": 6 for m in range(6, 10)})
    assert bill(a, idx, 1000)["metrics"]["assignment_year"] == 2026
    for bad in (True, -1, float("nan"), float("inf"), None, "1"):
        a["summer_peaks_kw"]["2025-06"] = bad
        with pytest.raises(ValueError, match="June–September"):
            ae.validate_account(a, idx)


def test_catalog_limits_and_solar_storage_rejection():
    plans = ae.catalog()
    assert {p["id"] for p in plans} == {"RES", "SV1", "SV2"}
    for plan in plans:
        assert plan["equipment_modes"] == ["grid_only"] and plan["solar_modes"] == []
        assert plan["coverage"] == [{"start": "2025-01-01", "end": "2026-11-30"}]
        assert plan["bill_date_coverage"] == [{"start": "2025-01-01", "end": "2026-12-02"}]
        assert "metered production" in " ".join(plan["limitations"]) and ae.SOLAR_RATE in plan["sources"]
        a, idx = case(plan["id"])
        for eq in ({"pv": True}, {"battery": True}, {"pv": True, "battery": True},
                   {"pv": False, "pv_dc_kw": 2}, {"pv_ac_kw": .01}, {"battery": False, "battery_kw": 2}):
            with pytest.raises(ValueError, match="grid-only"):
                calculate_cycle(ae.UTILITY, idx, np.zeros(len(idx)), np.zeros(len(idx)), a, equipment=eq)
        with pytest.raises(ValueError, match="credits"):
            ae.validate_state(a, idx, state={"opening_credit_usd": 2})
        with pytest.raises(ValueError, match="zero exports"):
            calculate_cycle(ae.UTILITY, idx, np.ones(len(idx)), np.ones(len(idx)), a)
        for export, charging in [(True, False), (False, True)]:
            with pytest.raises(ValueError):
                ae.validate_dispatch_inputs(a, [1.], export_enabled=export, grid_charging=charging)
        with pytest.raises(ValueError):
            ae.validate_account(ae.defaults(plan["id"]), idx)
