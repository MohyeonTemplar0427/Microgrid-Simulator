"""AEP Texas Central final-day delivery rates and separately assigned June billing month."""
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal as D

import pytest

from src.billing.aep_tx_central_delivery import delivery_rates


def rates(period, schedule="residential"):
    first = date.fromisoformat(period + "-01")
    last = first.replace(day=monthrange(first.year, first.month)[1])
    return delivery_rates(schedule, first, last, bill_date=last, billing_month=first)


# TXU published delivery summaries and filed adjustments. The September 19
# table predates the RCE cessation. June NDC is separate from TXU's headline.
@pytest.mark.parametrize("period,res,small", [
    ("2025-01", ".059908021590", ".043767796710"),
    ("2025-03", ".052411021590", ".040596796710"),
    ("2025-06", ".052553021590", ".041234796710"),
    ("2025-09", ".060563", ".044399"),
    ("2026-04", ".058272", ".045831"),
    ("2026-05", ".058272", ".045831"),
    ("2026-06", ".058458", ".046005"),
    ("2026-10", ".056898", ".044218"),
])
def test_independent_effective_delivery_factors(period, res, small):
    for schedule, value, customer, meter in (
        ("residential", res, "1.27", "1.97"), ("secondary_le_10_kw", small, "1.45", "4.21")
    ):
        record = rates(period, schedule)
        assert record.monthly == {"customer_charge": D(customer), "metering_charge": D(meter)}
        energy = sum(record.per_kwh.values()) + record.income_tax_refund_fraction * record.per_kwh["distribution_system_charge"]
        assert energy == D(value)
        expected_itr = D("-.008135") if period < "2025-09" else D(0)
        assert record.income_tax_refund_fraction == expected_itr
        assert any(f"TexasMeterReadingSchedule{period[:4]}.xls" in url for url in record.sources)
        assert any("59398_16" in url for url in record.sources)


@pytest.mark.parametrize("schedule,col", [("residential", 0), ("secondary_le_10_kw", 1)])
def test_rider_changes_class_and_clocks(schedule, col):
    cases = (
        ("2025-01", "distribution_cost_recovery", ".001138", ".001786"),
        ("2025-04", "system_restoration_charge", ".001170", ".001259"),
        ("2025-05", "system_restoration_charge", ".001126", ".001723"),
        ("2025-05", "nuclear_decommissioning", "0", "0"),
        ("2025-06", "nuclear_decommissioning", ".000186", ".000174"),
        ("2025-07", "nuclear_decommissioning", "0", "0"),
        ("2025-06", "regulatory_asset_recovery", ".000233", ".000171"),
        ("2025-07", "regulatory_asset_recovery", "0", "0"),
        ("2025-08", "distribution_cost_recovery", ".002712", ".004234"),
        ("2025-08", "adfit_credit", "-.000072", "-.000071"),
        ("2025-08", "rate_case_expense", ".0000852", ".0001420"),
        ("2025-09", "rate_case_expense", "0", "0"),
        ("2026-02", "transition_charge_3", "-.001801", "-.006599"),
        ("2026-03", "transition_charge_3", "-.001801", "-.006599"),
        ("2026-04", "transition_charge_3", "0", "0"),
        ("2026-03", "distribution_cost_recovery", ".004277", ".006536"),
        ("2026-09", "distribution_cost_recovery", ".003660", ".005594"),
        ("2026-11", "transmission_cost_recovery", ".017194", ".009298"),
    )
    for period, key, res, small in cases:
        assert rates(period, schedule).per_kwh[key] == D((res, small)[col])


@pytest.mark.parametrize("period,match", [("2026-01", "TC-3"), ("2026-07", "RAR"), ("2026-08", "RAR"),
                                         ("2024-12", "coverage"), ("2026-12", "coverage")])
def test_unverified_cycle_is_rejected(period, match):
    with pytest.raises(ValueError, match=match):
        rates(period)


def test_reject_other_dates_and_assignments():
    first, last = date(2025, 6, 1), date(2025, 6, 30)
    for start, end, bill, assigned in (
        (first + timedelta(days=1), last, last, first), (first, last - timedelta(days=1), last, first),
        (first, last, last + timedelta(days=1), first), (first, last, None, first),
        (first, last, last, date(2025, 7, 1)), (first, last, last, None),
    ):
        with pytest.raises(ValueError, match="cycle"):
            delivery_rates("secondary_le_10_kw", start, end, bill_date=bill, billing_month=assigned)
    for bad in ("secondary_le_10_kva", "secondary_gt_10_kw", None, []):
        with pytest.raises(ValueError, match="schedule"):
            delivery_rates(bad, first, last, bill_date=last, billing_month=first)
