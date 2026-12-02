from decimal import Decimal

import pytest

from src.billing.cps_energy_rates import MONTHS, rates_for_month


@pytest.mark.parametrize(
    "month,fuel,reg_re,reg_pl",
    [
        ("2025-01", ".00698", ".01293", ".01012"),
        ("2025-02", ".02412", ".01426", ".01076"),
        ("2025-10", ".02782", ".01426", ".01076"),
        ("2025-11", ".01752", ".01686", ".01257"),
        ("2026-01", ".02127", ".01686", ".01257"),
        ("2026-02", ".04265", ".01576", ".01213"),
        ("2026-11", ".02731", ".01576", ".01213"),
    ],
)
def test_fuel_and_regulatory_regime_boundaries(month, fuel, reg_re, reg_pl):
    for plan, expected in (("RE", reg_re), ("PL", reg_pl)):
        adjustment = rates_for_month(month, plan)
        assert (adjustment.fuel, adjustment.regulatory) == (Decimal(fuel), Decimal(expected))
        assert len(adjustment.sources) == len(adjustment.source_sha256) == 1
        assert adjustment.sources[0].endswith(".pdf")
        assert len(bytes.fromhex(adjustment.source_sha256[0])) == 32
    assert rates_for_month(month, "RES") == rates_for_month(month, "RE")


def test_selected_months_reconcile_to_published_combined_columns():
    expected_months = tuple(
        f"{year}-{month:02d}" for year, stop in ((2025, 13), (2026, 12)) for month in range(1, stop)
    )
    assert MONTHS == expected_months
    # The two independently retrieved rolling tables covering each month
    # reconciled to the same three column sums in the source receipt.
    for plan, combined in (("RE", ".91718"), ("PL", ".83370")):
        factors = [rates_for_month(month, plan) for month in MONTHS]
        assert sum(row.fuel for row in factors) == Decimal(".56773")
        assert sum(row.fuel + row.regulatory for row in factors) == Decimal(combined)


@pytest.mark.parametrize("month", ["2024-12", "2026-12", "2025-1", "2025-02-01", None])
def test_reject_unverified_or_ambiguous_month(month):
    with pytest.raises(ValueError, match="completed CPS billing month"):
        rates_for_month(month, "RE")


def test_reject_unverified_customer_class():
    with pytest.raises(ValueError, match="residential RE or commercial PL"):
        rates_for_month("2025-06", "LLP")
