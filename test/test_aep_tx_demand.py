"""Independent AEP Texas Central demand delivery tariff and REP summary reconciliations."""
from calendar import monthrange
from datetime import date
from decimal import Decimal as D

import pytest

from src.billing.aep_tx_demand import demand_rates


def rates(period):
    first = date.fromisoformat(period + "-01")
    last = first.replace(day=monthrange(first.year, first.month)[1])
    return demand_rates(first, last, bill_date=last, billing_month=first)


@pytest.mark.parametrize("period,expected", [
    ("2025-01", "250.035490360"), ("2025-03", "244.200600360"),
    ("2025-05", "247.162080360"), ("2025-06", "248.290032360"),
    ("2025-07", "246.216450360"), ("2025-08", "249.961500360"),
    ("2025-12", "252.137810"), ("2026-02", "238.339634"), ("2026-03", "240.128946"),
    ("2026-04", "257.694066"), ("2026-06", "258.822018"), ("2026-11", "252.444036"),
])
def test_filed_bill_with_distinct_current_and_ratcheted_demands(period, expected):
    record = rates(period)
    fixed = sum(record.monthly.values())
    actual = D(18)
    ratcheted = D(24)  # 80% of a measured 30 kW prior maximum.
    base = fixed + actual * record.per_ncp_kw["distribution_system_charge"]
    result = (fixed + D(4000) * sum(record.per_kwh.values()) + actual * sum(record.per_ncp_kw.values())
              + ratcheted * sum(record.per_billing_kw.values()) + base * record.income_tax_refund_fraction)
    assert result == D(expected)
    assert set(record.per_billing_kw) == {
        "transition_charge_3", "nuclear_decommissioning", "system_restoration_charge", "adfit_credit"}
    assert any("56165_433" in url for url in record.sources)
    assert any(f"TexasMeterReadingSchedule{period[:4]}" in url for url in record.sources)


@pytest.mark.parametrize("period,monthly,per_kwh,effective_kw", [
    ("2025-03", "21.821030", ".0007333", "12.120597020"),
    ("2025-06", "21.821030", ".0007333", "12.290990020"),
    ("2025-12", "22", ".000670", "12.552727"),
    ("2026-04", "22", ".000743", "12.792867"),
])
def test_independent_published_composites(period, monthly, per_kwh, effective_kw):
    # March is the Ambit May 10 illustration before the May 30 SRC change.
    # June TXU prints rounded RAR and omits the assigned June NDC (see source ledger).
    record = rates(period)
    assert sum(record.monthly.values()) * (1 + record.income_tax_refund_fraction) == D(monthly)
    assert sum(record.per_kwh.values()) == D(per_kwh)
    kw = sum(record.per_ncp_kw.values()) + sum(record.per_billing_kw.values())
    assert kw + record.per_ncp_kw["distribution_system_charge"] * record.income_tax_refund_fraction == D(effective_kw)


@pytest.mark.parametrize("period,match", [
    ("2024-12", "coverage"), ("2026-01", "TC-3"), ("2026-07", "RAR"),
    ("2026-08", "RAR"), ("2026-12", "coverage"),
])
def test_unverified_periods(period, match):
    with pytest.raises(ValueError, match=match):
        rates(period)


def test_cycle_end_and_assigned_month():
    first, last = date(2025, 6, 1), date(2025, 6, 30)
    for start, end, bill, month in (
        (first, last, last, date(2025, 7, 1)), (first, last, date(2025, 7, 2), first),
        (date(2025, 6, 2), last, last, first), (first, date(2025, 6, 29), last, first),
    ):
        with pytest.raises(ValueError, match="cycle"):
            demand_rates(start, end, bill_date=bill, billing_month=month)
