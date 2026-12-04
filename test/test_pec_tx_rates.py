from datetime import date
from decimal import Decimal

import pytest

from src.billing.pec_tx_rates import MONTHS, VERIFIED_THROUGH, rates_for_month


def test_coverage_is_complete_service_months_as_of_verification():
    assert VERIFIED_THROUGH == date(2026, 12, 2)
    assert MONTHS == tuple(f"2025-{m:02}" for m in range(1, 13)) + tuple(
        f"2026-{m:02}" for m in range(1, 12)
    )


@pytest.mark.parametrize("plan,month,fixed,delivery,power", [
    ("RFR", "2025-02", "22.50", ".028405", ".058500"),
    ("SP3", "2025-02", "37.50", ".021977", ".058500"),
    ("SP3", "2025-03", "57.50", ".026506", ".061900"),
    ("SP3", "2026-02", "57.50", ".026506", ".061900"),
    ("SP3", "2026-03", "57.50", ".026506", ".065900"),
    ("SP1", "2025-02", "37.50", ".021977", ".058500"),
    ("RFR", "2025-03", "32.50", ".022546", ".061900"),
    ("SP1", "2025-03", "37.50", ".007849", ".061900"),
    ("RFR", "2026-02", "32.50", ".022546", ".061900"),
    ("SP1", "2026-02", "37.50", ".007849", ".061900"),
    ("RFR", "2026-03", "32.50", ".022546", ".065900"),
    ("SP1", "2026-03", "37.50", ".007849", ".065900"),
])
def test_both_march_board_revisions(plan, month, fixed, delivery, power):
    row = rates_for_month(month, plan)
    assert (row.availability, row.delivery, row.base_power) == tuple(map(Decimal, (fixed, delivery, power)))
    assert (row.paperless_credit, row.bank_draft_credit) == (
        (Decimal("1.00"), Decimal("1.50")) if plan == "RFR" else (0, 0)
    )


@pytest.mark.parametrize("through,months,factor,source", [
    ("2025-05", 5, ".023644", "d55bc5b6"),
    ("2025-09", 4, ".013909", "SAMPLE-BILL"),
    ("2026-05", 8, ".019930", "SAMPLE-BILL"),
    ("2026-09", 4, ".013900", "20260712144050"),
    ("2026-11", 2, ".020688", "Tariff_and_Business_Rules.pdf"),
])
def test_shared_transmission_rate_and_source_each_service_month(through, months, factor, source):
    end = MONTHS.index(through) + 1
    for month in MONTHS[end - months:end]:
        for plan in ("RFR", "SP1", "SP3"):
            row = rates_for_month(month, plan)
            assert row.tcos == Decimal(factor)
            assert any(source in url for url in row.sources)


@pytest.mark.parametrize("month", [None, "", "2024-12", "2025-3", "2026-12", "2027-01", "2026-12-01"])
def test_reject_unverified_incomplete_or_ambiguous_month(month):
    with pytest.raises(ValueError, match="complete PEC service month"):
        rates_for_month(month, "RFR")


@pytest.mark.parametrize("plan", [None, "rfr", "SP-3PH-TOU", "TOU", "RES"])
def test_require_verified_flat_schedule(plan):
    with pytest.raises(ValueError, match="flat service"):
        rates_for_month("2025-01", plan)
