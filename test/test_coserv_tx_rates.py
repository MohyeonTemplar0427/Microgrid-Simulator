from datetime import date
from decimal import Decimal

import pytest

from src.billing.coserv_tx_rates import MONTHS, VERIFIED_THROUGH, base_for_month, rates_for_month


@pytest.mark.parametrize("year,pcrfs,scrf", [
    (2025, (10, 10, 10, 5, 5, 5, 8, 10, 10, 10, 15, 15), ".0049"),
    (2026, (15, 15, 15, 8, 6, 6, 5, 5, 10, 13, 13), ".0045"),
])
def test_each_published_billing_month_and_adjustment_sign(year, pcrfs, scrf):
    months = tuple(f"{year}-{m:02}" for m in range(1, len(pcrfs) + 1))
    assert tuple(m for m in MONTHS if m.startswith(str(year))) == months
    for month, mills in zip(months, pcrfs):
        for plan in ("RES", "COM"):
            rates = rates_for_month(month, plan)
            assert rates.pcrf == -Decimal(mills) / 1000
            assert rates.scrf == Decimal(scrf)
            assert len(rates.sources) >= 2
            assert all("coserv.com" in url for url in rates.sources)


@pytest.mark.parametrize("month,plan,fee,base", [
    ("2025-10", "RES", 10, ".127400"), ("2025-11", "RES", 15, ".123281"),
    ("2025-10", "COM", 25, ".136943"), ("2025-11", "COM", 30, ".133524"),
    ("2026-11", "RES", 15, ".123281"), ("2026-12", "RES", 20, ".123281"),
    ("2026-11", "COM", 30, ".133524"), ("2026-12", "COM", 40, ".133524"),
])
def test_customer_and_base_charge_boundaries(month, plan, fee, base):
    monthly, per_kwh, sources = base_for_month(month, plan)
    assert (monthly, per_kwh) == (fee, Decimal(base))
    assert sources
    if month == "2026-12":
        assert any("2026-electric-notice" in s for s in sources)


@pytest.mark.parametrize("plan,expected", [("RES", ".119781"), ("COM", ".130024")])
def test_april_2026_published_energy_charge(plan, expected):
    r = rates_for_month("2026-04", plan)
    assert r.energy + r.pcrf + r.scrf == Decimal(expected)


def test_december_2026_fee_does_not_supply_an_unpublished_pcrf():
    assert VERIFIED_THROUGH == date(2026, 12, 2)
    for plan in ("RES", "COM"):
        with pytest.raises(ValueError, match="PCRF and SCRF"):
            rates_for_month("2026-12", plan)


@pytest.mark.parametrize("month", [None, "", "2024-12", "2025-1", "2026-01-01", "2027-01"])
def test_unverified_or_ambiguous_month_rejected(month):
    with pytest.raises(ValueError, match="month"):
        rates_for_month(month, "RES")


@pytest.mark.parametrize("code", [None, "res", "TOU", "DG", "PUBLIC"])
def test_other_base_schedules_rejected(code):
    with pytest.raises(ValueError, match="35 kW"):
        rates_for_month("2025-01", code)
