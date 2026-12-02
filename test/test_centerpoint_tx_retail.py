"""Reconcile Houston issuer label disclosures using independent Decimal arithmetic."""
from decimal import Decimal, ROUND_HALF_UP

import pytest

from src.billing.centerpoint_tx_retail import FIXED_OFFERS


def average_cents(total, kwh):
    return (100 * total / kwh).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


@pytest.mark.parametrize("plan,tdu_kwh,printed", [
    ("fourchange_onerta24lah_c", ".038264", ("16.4", "15.5", "15.0")),
    ("fourchange_onerta24maa_c", ".043380", ("17.3", "16.4", "15.9")),
])
def test_one_rate_24_efl_against_issue_date_delivery_summary(plan, tdu_kwh, printed):
    # TXU August 11, 2024 and March 1, 2025 summaries. Fixed part is $4.39 on both.
    row = FIXED_OFFERS[plan]
    assert row["schedule"] == "residential" and row["positive_usage_required"]
    for kwh, expected in zip((500, 1000, 2000), printed, strict=True):
        supplier = Decimal(row["monthly"]) + kwh * Decimal(row["per_kwh"])
        delivery = Decimal("4.39") + kwh * Decimal(tdu_kwh)
        assert average_cents(supplier + delivery, kwh) == Decimal(expected)


@pytest.mark.parametrize("plan,printed", [
    ("ambit_tsc12_20250510_cnp", ("16.8", "17.6", "17.6")),
    ("ambit_tsc24_20250510_cnp", ("15.4", "16.2", "16.2")),
])
def test_ambit_efl_small_meter_and_two_demand_comparisons(plan, printed):
    # The second/third examples use a different delivery class. The EFL prints
    # the assumed billing determinants directly and does not establish the
    # classification, power factor or metered kVA for an individual customer.
    comparisons = (
        (1500, 7, ".035603", "4.96", "0"),
        (2500, 11, ".000720", "13.41", "9.363393"),
        (3500, 16, ".000720", "13.41", "9.363393"),
    )
    row = FIXED_OFFERS[plan]
    assert row["schedule"] == "secondary_le_10_kva"
    assert row["usage_fee_below_kwh"] == 1250 and Decimal(row["usage_fee_usd"]) == Decimal("9.99")
    for (kwh, demand, tdu_energy, tdu_fixed, tdu_demand), expected in zip(comparisons, printed, strict=True):
        supplier = Decimal(row["monthly"]) + kwh * Decimal(row["per_kwh"])
        delivery = Decimal(tdu_fixed) + kwh * Decimal(tdu_energy) + demand * Decimal(tdu_demand)
        assert average_cents(supplier + delivery, kwh) == Decimal(expected)


def test_september_label_with_unreconciled_500_kwh_example_is_excluded():
    # September 2 2025 Houston One Rate 24 prints 18.8. TXU September 1
    # published delivery total excludes a temporary negative bill credit.
    supply = Decimal("4.95") + 500 * Decimal(".109686")
    delivery = Decimal("4.90") + 500 * Decimal(".058104")
    assert average_cents(supply + delivery, 500) == Decimal("18.7")
    assert average_cents(supply + delivery - 500 * Decimal(".000215"), 500) == Decimal("18.7")
    assert "fourchange_onerta24mac_c" not in FIXED_OFFERS
