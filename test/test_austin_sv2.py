"""Austin Energy SV2 demand and regulatory charges, checked against independent fee sheets."""
import cvxpy as cp
import numpy as np
import pandas as pd
import pytest

from src.billing import austin_energy as ae
from src.billing.regional import calculate_cycle
from src.billing.regional_math import BillingMath


def case(month="2026-10"):
    start = pd.Timestamp(month + "-01", tz="America/Chicago")
    idx = pd.date_range(start, start + pd.offsets.MonthBegin(), inclusive="left", freq="15min")
    a = ae.hypothetical_defaults("SV2", day=start.date().isoformat())
    readings = np.zeros(len(idx))
    readings[:800] = 25  # 5,000 kWh, 25 kW maximum demand.
    return a, idx, readings


# Independent fixed-quantity results from the monthly City fee sheets and ordinary tax profile.
@pytest.mark.parametrize("issued,demand,regulatory,subtotal,total", [
    ("2025-03", 234, 93.25, 730.32, 790.57),
    ("2025-05", 234, 93.25, 719.47, 778.82),
    ("2025-11", 245.75, 93.25, 748.98, 810.77),
    ("2026-07", 245.75, 93.25, 738.68, 799.63),
    ("2026-10", 258, 125.75, 786.68, 851.59),
])
def test_sv2_independent_subtotal_and_symbolic_parity(issued, demand, regulatory, subtotal, total):
    a, idx, k = case(issued)
    zero = np.zeros(len(idx))
    bill = calculate_cycle(ae.UTILITY, idx, k, zero, a)
    assert bill["is_complete_bill"] and bill["metrics"]["billed_demand_kw"] == 25
    assert bill["lines"]["demand"] == demand and bill["lines"]["regulatory"] == regulatory
    assert bill["metrics"]["taxable_amount_usd"] == subtotal and bill["total_usd"] == total
    expr = ae.charge_lines(idx, cp.Constant(k), cp.Constant(zero), a, math=BillingMath(idx, convex=True, power_bound=25))
    assert expr["lines"] == pytest.approx(bill["unrounded_lines"])


@pytest.mark.parametrize("average,accepted", [(9.999, False), (10, True), (299.999, True), (300, False)])
def test_sv2_assignment_uses_annual_average(average, accepted):
    a, idx, k = case()
    a["summer_peaks_kw"] = dict.fromkeys(a["summer_peaks_kw"], average)
    if accepted:
        # One 15-minute peak can exceed the assignment threshold.
        k[0] = 311.25
        bill = calculate_cycle(ae.UTILITY, idx, k, np.zeros(len(idx)), a)
        assert bill["metrics"]["billed_demand_kw"] == 311.25
        assert bill["metrics"]["prior_summer_average_kw"] == average
    else:
        with pytest.raises(ValueError, match="below 300"):
            ae.validate_account(a, idx)


def test_sv2_meter_checks_and_power_factor_boundary():
    a, idx, k = case()
    for bad in [None, {}, {"2026-10-31": True}, {"2026-10-31": .89999}, {"2026-10-31": 1.0001},
                {"2026-10-30": .97}, {"2026-10-31": float("nan")}]:
        with pytest.raises(ValueError, match="power factor"):
            ae.validate_account({**a, "peak_power_factors": bad}, idx)
    with pytest.raises(ValueError, match="power factor"):
        ae.validate_account({**a, "power_factor_source": ""}, idx)
    ae.validate_account({**a, "peak_power_factors": {"2026-10-31": .90}}, idx)
    with pytest.raises(ValueError, match="consecutive|complete"):
        ae.validate_account(a, idx.delete(17))
    # A new year on the bill triggers a new assignment review.
    a, idx, k = case("2025-12")
    a["bill_date"] = "2026-01-01"
    with pytest.raises(ValueError, match="annual"):
        ae.validate_account(a, idx)


def test_sv2_distinct_kwh_and_kw_and_rendered_date():
    a, idx, usage = case("2026-09")
    a["bill_date"] = "2026-10-02"
    other = usage.copy()
    other[:400] = 50
    other[400:800] = 0
    assert sum(usage) == sum(other)
    old, new = [calculate_cycle(ae.UTILITY, idx, k, np.zeros(len(idx)), a) for k in (usage, other)]
    assert new["lines"]["energy"] == old["lines"]["energy"]
    assert new["lines"]["demand"] == old["lines"]["demand"] * 2 == 516
    assert new["lines"]["regulatory"] == old["lines"]["regulatory"] * 2 == 251.50
