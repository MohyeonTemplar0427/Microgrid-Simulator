"""TNMP filed components, whole-cycle arithmetic, rate boundaries and cycle 99 dates."""
from calendar import monthrange
from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest

from src.billing.tnmp_tx_delivery import delivery_bill_date, delivery_rates


def month_rates(service_month, schedule):
    first = date.fromisoformat(service_month + "-01")
    last = first.replace(day=monthrange(first.year, first.month)[1])
    return delivery_rates(schedule, first, last, bill_date=delivery_bill_date(last))


@pytest.mark.parametrize("month,res,small", [
    ("2025-01", ".064135", ".061545"), ("2025-03", ".057054", ".062198"),
    ("2025-05", ".057054", ".062198"), ("2025-06", ".061526", ".068397"),
    ("2025-07", ".061526", ".068397"), ("2025-09", ".072055", ".070204"),
    ("2025-11", ".072055", ".070204"), ("2025-12", ".072370", ".070647"),
    ("2026-01", ".072370", ".070647"), ("2026-03", ".072739", ".074415"),
    ("2026-04", ".064665", ".073601"), ("2026-07", ".064665", ".073601"),
    ("2026-09", ".077710", ".012868"), ("2026-10", ".077710", ".012868"),
])
def test_tariff_regimes_and_puct_aggregate_rates(month, res, small):
    for schedule, expected in (("residential", res), ("secondary_le_5_kw", small)):
        rates = month_rates(month, schedule)
        assert sum(rates.per_kwh.values()) == Decimal(expected)
        assert any("TNMP%20Retail%20Tariff" in url for url in rates.sources)
        assert any("meter-reading-schedules" in url for url in rates.sources)


def test_minimum_and_changes_to_underlying_fixed_charges():
    for schedule, old, new in (("residential", ("1.13", "6.72"), ("1.70", "5.86")),
                               ("secondary_le_5_kw", ("0.74", "7.62"), ("1.75", "6.40"))):
        before = month_rates("2026-07", schedule)
        after = month_rates("2026-09", schedule)
        assert before.monthly == dict(zip(("customer_charge", "metering_charge"), map(Decimal, old)))
        assert after.monthly == dict(zip(("customer_charge", "metering_charge"), map(Decimal, new)))
        assert after.per_kwh['distribution_cost_recovery'] == 0
        assert after.per_kwh['rate_case_expense'] > 0
        assert after.per_kwh['hurricane_cost_recovery'] > 0


def test_signed_efficiency_credit_and_kwh_dcrf():
    small = month_rates("2025-06", "secondary_le_5_kw")
    assert small.per_kwh["energy_efficiency_cost_recovery"] == Decimal("-.001871")
    assert small.per_kwh["distribution_cost_recovery"] == Decimal(".020673")


@pytest.mark.parametrize("month,reason", [
    ("2025-02", "EECRF"), ("2025-08", "TCRF"), ("2026-02", "EECRF"), ("2026-08", "TCRF"),
    ("2026-11", "Rider IS"), ("2026-12", "coverage"), ("2024-12", "month-end"), ("2027-01", "month-end"),
])
def test_unverified_cycle_allocation_and_dates_fail_closed(month, reason):
    for schedule in ("residential", "secondary_le_5_kw"):
        with pytest.raises(ValueError, match=reason):
            month_rates(month, schedule)


def test_invoice_schedule_and_full_cycle_required():
    first, last = date(2025, 12, 1), date(2025, 12, 31)
    assert delivery_bill_date(last) == date(2026, 1, 2)
    assert delivery_bill_date(date(2026, 7, 31)) == date(2026, 8, 1)
    for bill_date in (last, last + timedelta(days=1), datetime(2026, 1, 2)):
        with pytest.raises(ValueError, match="invoice date"):
            delivery_rates("residential", first, last, bill_date=bill_date)
    with pytest.raises(ValueError, match="complete calendar month"):
        delivery_rates("residential", first + timedelta(days=1), last, bill_date=delivery_bill_date(last))
    with pytest.raises(ValueError, match="complete calendar month"):
        delivery_rates("residential", first, last - timedelta(days=1), bill_date=delivery_bill_date(last))
    with pytest.raises(ValueError, match="schedule"):
        month_rates("2026-10", "secondary_gt_5_kw")
