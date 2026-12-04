"""Published Houston delivery components, dates and ordinary metered cycle boundaries."""
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

import pytest

from src.billing.centerpoint_tx_delivery import TC5_NOTICE, delivery_rates


def rates(start, schedule):
    first = date.fromisoformat(start)
    last = first.replace(day=monthrange(first.year, first.month)[1])
    return delivery_rates(schedule, first, last, bill_date=last)


# Whole-cycle benchmarks in dollars per imported kWh, before the separate
# monthly fee. The source ledger identifies the dated books and independent
# REP delivery tables. June 2025 and April 2026 match TXU's posted examples.
@pytest.mark.parametrize("start,res,small", [
    ("2025-01-01", ".053509", ".037296"),
    ("2025-03-01", ".043380", ".036958"),
    ("2025-06-01", ".042392", ".035603"),
    ("2025-07-01", ".044608", ".037601"),
    ("2025-08-01", ".044393", ".037267"),
    ("2025-10-01", ".059027", ".037579"),
    ("2025-11-01", ".059027", ".037579"),
    ("2026-01-01", ".060009", ".038493"),
    ("2026-04-01", ".049993", ".038982"),
    ("2026-05-01", ".049715", ".038653"),
    ("2026-06-01", ".051461", ".040249"),
    ("2026-08-01", ".049811", ".039224"),
    ("2026-09-01", ".065333", ".042983"),
    ("2026-10-01", ".065333", ".042983"),
])
def test_delivery_rates_and_monthly_units(start, res, small):
    for schedule, expected, old_base, new_base in (
        ("residential", res, "4.39", "4.90"), ("secondary_le_10_kva", small, "4.58", "4.96")
    ):
        record = rates(start, schedule)
        assert sum(record.per_kwh.values()) == Decimal(expected)
        assert sum(record.monthly.values()) == Decimal(old_base if start < "2025-04-28" else new_base)
        assert record.sources[0].startswith("https://assets.centerpointenergy.com/")
        assert all(isinstance(v, Decimal) for v in record.per_kwh.values())


def test_component_allocation_and_tc5_meter_read():
    early = rates("2025-01-01", "secondary_le_10_kva")
    assert early.per_kwh["distribution_cost_recovery"] == Decimal(".003781")
    assert early.per_kwh["src_adfit_refund"] == Decimal("-.000396")
    july = rates("2025-07-01", "residential")
    assert july.per_kwh["distribution_cost_recovery"] == Decimal(".002216")
    may = rates("2026-05-01", "residential")
    assert may.per_kwh["tc5_refund"] == Decimal("-.000278")
    assert may.per_kwh["system_restoration_iii"] == Decimal(".002848")
    assert may.per_kwh["adfit_iii"] == Decimal("-.000418")
    assert TC5_NOTICE in may.sources
    sept = rates("2026-09-01", "secondary_le_10_kva")
    assert sept.per_kwh["distribution_cost_recovery"] == Decimal(".005490")
    assert sept.per_kwh["system_restoration_ii"] == Decimal(".000627")
    assert sept.per_kwh["adfit_ii"] == Decimal("-.000023")


@pytest.mark.parametrize("period", ["2025-02-01", "2025-04-01", "2025-09-01", "2025-12-01", "2026-02-01"])
def test_reject_unresolved_crossing_cycles(period):
    with pytest.raises(ValueError, match="mid-cycle allocation"):
        rates(period, "residential")


def test_scheduled_read_and_calendar_scope():
    first, last = date(2026, 5, 1), date(2026, 5, 31)
    for start, end, bill in [(first, last, None), (first, last, last + timedelta(days=1)),
                             (date(2026, 5, 2), last, last), (first, date(2026, 5, 30), date(2026, 5, 30))]:
        with pytest.raises(ValueError, match="calendar cycle"):
            delivery_rates("secondary_le_10_kva", start, end, bill_date=bill)
    for period in ["2024-12-01", "2026-11-01"]:
        with pytest.raises(ValueError, match="coverage"):
            rates(period, "residential")
    for bad in ["secondary_le_10_kw", "secondary_gt_10_kva", [], None]:
        with pytest.raises(ValueError, match="schedule"):
            delivery_rates(bad, first, last, bill_date=last)
