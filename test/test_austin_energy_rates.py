from datetime import date
from decimal import Decimal

import pytest

from src.billing.austin_energy_rates import MONTHS, VERIFIED_THROUGH, rates_for_month


def test_monthly_secondary_psa_and_administrative_adjustment():
    expected = (
        [(".05322", "-.00987")] * 4
        + [(".05322", "-.01204")] * 6
        + [(".04118", "0")]
        + [(".04118", "-.00206")] * 10
        + [(".03912", "0")] * 3
    )
    assert MONTHS == tuple(f"{year}-{month:02d}" for year in (2025, 2026) for month in range(1, 13))
    assert VERIFIED_THROUGH == date(2026, 12, 2)
    for month, (psa, adjustment) in zip(MONTHS, expected, strict=True):
        for plan in ("RES", "SV1", "SV2"):
            row = rates_for_month(month, plan)
            assert (row.psa, row.psa_adjustment) == (Decimal(psa), Decimal(adjustment))
            assert all(url.startswith("https://") for url in row.sources)
            assert len(row.sources) >= 2


@pytest.mark.parametrize(
    "month,plan,customer,unit_rates,regulatory,benefits",
    [
        ("2025-01", "RES", "15.00", ".04106 .05138 .07525 .10884", ".01338", ".00999"),
        ("2025-05", "SV1", "36.41", ".02980", ".01338", ".00742"),
        ("2025-11", "RES", "16.50", ".04640 .05138 .07525 .10884", ".01338", ".01275"),
        ("2026-07", "SV1", "38.23", ".03129", ".01338", ".00948"),
        ("2026-10", "RES", "17.35", ".04872 .05395 .07901 .11428", ".01799", ".01097"),
        ("2026-12", "SV1", "40.14", ".03285", ".01799", ".00856"),
    ],
)
def test_inside_city_tariff_against_clerk_fee_sheets(month, plan, customer, unit_rates, regulatory, benefits):
    row = rates_for_month(month, plan)
    assert row.customer == Decimal(customer)
    assert row.tier_rates == tuple(map(Decimal, unit_rates.split()))
    assert row.tier_limits == ((300, 900, 2000) if plan == "RES" else ())
    assert row.regulatory == Decimal(regulatory)
    assert row.customer_assistance + row.service_area + row.energy_efficiency == Decimal(benefits)


@pytest.mark.parametrize("month", ["2024-12", "2027-01", "2026-9", "2026-10-01", None])
def test_reject_unverified_or_ambiguous_month(month):
    with pytest.raises(ValueError, match="rendered bill month"):
        rates_for_month(month, "RES")


@pytest.mark.parametrize("plan", ["Res", "SV3", "RES_OUTSIDE", None])
def test_require_verified_plan(plan):
    with pytest.raises(ValueError, match="inside-city"):
        rates_for_month("2026-11", plan)
