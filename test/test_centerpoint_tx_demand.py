"""Houston non-IDR sheet 6.3 against dated Ambit, TXU and PUCT delivery disclosures."""
from calendar import monthrange
from datetime import date
from decimal import Decimal

import pytest

from src.billing.centerpoint_tx_demand import demand_rates
from src.billing.centerpoint_tx_delivery import TC5_NOTICE


def month_rates(month):
    first = date.fromisoformat(month + "-01")
    last = first.replace(day=monthrange(first.year, first.month)[1])
    return demand_rates(first, last, bill_date=last)


@pytest.mark.parametrize("month,monthly,energy,demand", [
    ("2025-01", "10.41", ".000538", "9.846217"),
    ("2025-03", "10.41", ".000720", "9.525382"),
    ("2025-05", "13.41", ".000720", "9.363393"),
    ("2025-06", "13.41", ".000720", "9.363393"),
    ("2025-07", "13.41", ".000720", "9.715955"),
    ("2025-08", "13.41", ".000720", "9.653647"),
    ("2025-10", "13.41", ".000720", "10.221638"),
    ("2025-11", "13.41", ".000720", "10.221638"),
    ("2026-01", "13.41", ".000720", "10.368317"),
    ("2026-03", "13.41", ".000930", "10.103698"),
    ("2026-04", "13.41", ".000930", "10.103698"),
    ("2026-05", "13.41", ".000930", "10.001288"),
    ("2026-06", "13.41", ".000930", "10.298260"),
    ("2026-07", "13.41", ".000930", "10.298260"),
    ("2026-08", "13.41", ".000930", "9.926679"),
    ("2026-09", "13.41", ".000930", "10.815771"),
    ("2026-10", "13.41", ".000930", "10.815771"),
])
def test_complete_cycle_demand_and_energy_units(month, monthly, energy, demand):
    rates = month_rates(month)
    assert sum(rates.monthly.values()) == Decimal(monthly)
    assert rates.per_kwh == {"energy_efficiency_cost_recovery": Decimal(energy)}
    assert sum(rates.per_ncp_kva.values()) == Decimal(demand)
    assert rates.sources[0].startswith("https://assets.centerpointenergy.com/")


def test_itemized_demand_credit_and_read_dates():
    assert month_rates("2025-07").per_ncp_kva["distribution_cost_recovery"] == Decimal(".352562")
    assert month_rates("2025-08").per_ncp_kva["rate_reduction_credit"] == Decimal("-.062308")
    october = month_rates("2025-10")
    assert october.per_ncp_kva["rate_reduction_credit"] == 0
    assert october.per_ncp_kva["transmission_cost_recovery"] == Decimal("4.298786")
    may = month_rates("2026-05")
    assert may.per_ncp_kva["tc5_refund"] == Decimal("-.102410")
    assert TC5_NOTICE in may.sources
    assert month_rates("2026-08").per_ncp_kva["temporary_emergency_facilities"] == Decimal(".133331")
    assert month_rates("2026-09").per_ncp_kva["distribution_cost_recovery"] == Decimal("1.008963")


@pytest.mark.parametrize("kwh,kva,delivery,short_cents,long_cents", [
    (2500, 11, "118.207323", "17.6", "16.2"),
    (3500, 16, "165.744288", "17.6", "16.2"),
])
def test_ambit_may_2025_published_demand_examples(kwh, kva, delivery, short_cents, long_cents):
    rates = month_rates("2025-05")
    amount = sum(rates.monthly.values()) + sum(rates.per_kwh.values()) * kwh + sum(rates.per_ncp_kva.values()) * kva
    assert amount == Decimal(delivery)
    for supply, example_cents in ((Decimal(".129"), short_cents), (Decimal(".115"), long_cents)):
        assert ((amount / kwh + supply) * 100).quantize(Decimal(".1")) == Decimal(example_cents)


@pytest.mark.parametrize("month", ["2025-02", "2025-04", "2025-09", "2025-12", "2026-02"])
def test_unreconciled_midcycle_allocation(month):
    with pytest.raises(ValueError, match="mid-cycle"):
        month_rates(month)


def test_reject_noncalendar_read_invoice_and_coverage():
    for first, last, invoice in [
        (date(2026, 7, 2), date(2026, 7, 31), date(2026, 7, 31)),
        (date(2026, 7, 1), date(2026, 7, 30), date(2026, 7, 30)),
        (date(2026, 7, 1), date(2026, 7, 31), date(2026, 8, 1)),
    ]:
        with pytest.raises(ValueError, match="calendar cycle"):
            demand_rates(first, last, bill_date=invoice)
    for month in ("2024-12", "2026-11"):
        with pytest.raises(ValueError, match="coverage"):
            month_rates(month)
