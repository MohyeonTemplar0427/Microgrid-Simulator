"""Published TNMP NEC EFL and bill-date history comparisons (cents/kWh)."""
from calendar import monthrange
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

import pytest

from src.billing.tnmp_tx_retail import VARIABLE_OFFERS


# Each issue's illustrative TDU monthly dollars, TDU cents/kWh, and three
# average prices as printed in both the qualified EFL and NEC's bill history.
DISCLOSURES = {
    "nec_tnmp_res": (
        ("2025-02-01", "7.85", "6.4135", ("16.4", "14.8", "14.1")),
        ("2025-03-01", "7.85", "5.71", ("17.3", "15.8", "15")),
        ("2025-04-01", "7.85", "5.71", ("18", "16.5", "15.7")),
        ("2025-06-01", "7.85", "5.71", ("19", "17.5", "16.7")),
        ("2025-07-01", "7.85", "6.15", ("19.5", "18", "17.2")),
        ("2025-08-01", "7.85", "6.15", ("19.4", "17.9", "17.1")),
        ("2025-10-01", "7.85", "7.21", ("18.7", "17.2", "16.4")),
        ("2025-10-03", "7.85", "7.21", ("18.1", "16.6", "15.8")),
        ("2025-11-01", "7.85", "7.21", ("17.7", "16.2", "15.4")),
        ("2025-12-01", "7.85", "7.21", ("17.2", "15.7", "14.9")),
        ("2026-01-01", "7.85", "7.24", ("18.1", "16.6", "15.8")),
        ("2026-02-01", "7.85", "7.24", ("18.3", "16.8", "16")),
        ("2026-03-01", "7.85", "7.27", ("19", "17.5", "16.7")),
        ("2026-05-01", "7.85", "6.47", ("19", "17.4", "16.7")),
        ("2026-06-01", "7.85", "6.47", ("19.3", "17.7", "17")),
        ("2026-07-01", "7.85", "6.47", ("19.5", "17.9", "17.2")),
        ("2026-08-01", "7.85", "6.47", ("19.6", "18.1", "17.3")),
        ("2026-09-01", "7.85", "6.47", ("19", "17.4", "16.7")),
        ("2026-10-01", "7.56", "7.77", ("19.6", "18.1", "17.3")),
        ("2026-11-01", "7.56", "7.77", ("18.6", "17.1", "16.3")),
    ),
    "nec_tnmp_small": (
        ("2025-02-01", "8.36", "6.1545", ("14.1", "13.7", "13.5")),
        ("2025-03-01", "8.36", "6.21", ("15.8", "15.4", "15.2")),
        ("2025-04-01", "8.36", "6.22", ("16.5", "16.1", "15.9")),
        ("2025-07-01", "8.36", "6.8397", ("18.2", "17.8", "17.6")),
        ("2025-10-01", "8.36", "7.0204", ("16.5", "16.1", "15.9")),
        ("2025-11-01", "8.36", "7.0204", ("15.5", "15.1", "14.9")),
        ("2025-12-01", "8.36", "7.0204", ("15", "14.6", "14.4")),
        ("2026-01-01", "8.36", "7.0647", ("15.9", "15.5", "15.3")),
        ("2026-02-01", "8.36", "7.0647", ("16.1", "15.7", "15.5")),
        ("2026-03-01", "8.36", "7.4415", ("17.2", "16.8", "16.6")),
        ("2026-04-01", "8.36", "7.3601", ("17.2", "16.8", "16.6")),
        ("2026-05-01", "8.36", "7.3601", ("17.9", "17.4", "17.3")),
        ("2026-06-01", "8.36", "7.3601", ("18.2", "17.7", "17.6")),
        ("2026-07-01", "8.36", "7.3601", ("18.4", "17.9", "17.8")),
        ("2026-08-01", "8.36", "7.3601", ("18.5", "18.1", "17.9")),
        ("2026-09-01", "8.36", "7.3601", ("17.9", "17.4", "17.3")),
    ),
}


@pytest.mark.parametrize("plan,issue,tdu_base,tdu_energy,expected", [
    (plan, *case) for plan, cases in DISCLOSURES.items() for case in cases
])
def test_nec_recovers_published_tnmp_examples(plan, issue, tdu_base, tdu_energy, expected):
    offer = VARIABLE_OFFERS[plan][issue]
    tiers = (500, 1000, 2000) if plan == "nec_tnmp_res" else (1500, 2500, 3500)
    for kwh, published in zip(tiers, expected, strict=True):
        retail_dollars = Decimal(offer["monthly"]) + Decimal(offer["per_kwh"]) * kwh
        delivery_dollars = Decimal(tdu_base) + Decimal(tdu_energy) / 100 * kwh
        average = 100 * (retail_dollars + delivery_dollars) / kwh
        assert average.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP) == Decimal(published)


def test_verified_windows_are_exhaustive_and_close_before_unverified_labels():
    for plan, disclosures in DISCLOSURES.items():
        rates = VARIABLE_OFFERS[plan]
        assert set(rates) == {day for day, *_ in disclosures}
        for day, offer in rates.items():
            start = date.fromisoformat(day)
            last_day = 2 if day == "2025-10-01" else monthrange(start.year, start.month)[1]
            assert offer["label_date"] == day
            assert offer["bill_end"] == start.replace(day=last_day).isoformat()
            assert offer["source"].startswith("https://neccoopenergy.com/wp-content/uploads/")
            assert len(bytes.fromhex(offer["sha256"])) == 32
        assert "2025-01-01" not in rates
    residential = VARIABLE_OFFERS["nec_tnmp_res"]
    small = VARIABLE_OFFERS["nec_tnmp_small"]
    assert residential["2025-10-01"]["bill_end"] == "2025-10-02"
    assert residential["2025-10-03"]["per_kwh"] != residential["2025-10-01"]["per_kwh"]
    assert len(residential) == 20
    assert len(small) == 16
    assert "2025-10-01" in small and "2025-10-03" not in small
    assert "2025-07-01" in small and "2025-07-01" in residential
    for issue in ("2025-05-01", "2025-09-01", "2026-12-01"):
        assert issue not in residential and issue not in small
    for issue in ("2025-06-01", "2025-08-01", "2026-10-01", "2026-11-01"):
        assert issue in residential and issue not in small
    assert "2026-04-01" in small and "2026-04-01" not in residential
    assert small["2026-09-01"]["schedule"] == "secondary_le_5_kw"
    assert residential["2026-11-01"]["schedule"] == "residential"
