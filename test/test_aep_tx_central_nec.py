"""Published AEP Central NEC EFL and bill-date history comparisons (cents/kWh)."""
from calendar import monthrange
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

import pytest

from src.billing.aep_tx_central_nec import VARIABLE_OFFERS


# Each issue's illustrative TDU monthly dollars, TDU cents/kWh, and three
# average prices as printed in both the qualified EFL and NEC's bill history.
DISCLOSURES = {
    "nec_aep_central_res": (
        ("2025-02-01", "3.21", "5.9908", ("15.0", "13.9", "13.4")),
        ("2025-03-01", "3.21", "5.241", ("15.9", "14.8", "14.3")),
        ("2025-04-01", "3.21", "5.2411", ("16.6", "15.5", "15")),
        ("2025-05-01", "3.21", "5.2411", ("17", "15.9", "15.4")),
        ("2025-06-01", "3.21", "5.255", ("17.6", "16.5", "16")),
        ("2025-07-01", "3.21", "5.255", ("17.7", "16.6", "16.1")),
        ("2025-08-01", "3.21", "5.37", ("17.7", "16.6", "16.1")),
        ("2025-09-01", "3.21", "6.038", ("18", "16.9", "16.4")),
        ("2025-10-01", "3.24", "6.0563", ("16.6", "15.5", "15")),
        ("2025-10-03", "3.24", "6.0563", ("16", "14.9", "14.4")),
        ("2025-11-01", "3.24", "6.0563", ("15.6", "14.5", "14")),
        ("2025-12-01", "3.24", "6.0563", ("15.1", "14", "13.5")),
        ("2026-01-01", "3.24", "6.0563", ("16", "14.9", "14.4")),
        ("2026-02-01", "3.24", "5.8762", ("16", "14.9", "14.4")),
        ("2026-03-01", "3.24", "5.8791", ("16.7", "15.6", "15.1")),
        ("2026-04-01", "3.24", "5.8007", ("16.7", "15.6", "15.1")),
        ("2026-05-01", "3.24", "5.8272", ("17.4", "16.3", "15.8")),
        ("2026-06-01", "3.24", "5.8272", ("17.7", "16.6", "16.1")),
        ("2026-07-01", "3.24", "5.8272", ("17.9", "16.8", "16.3")),
        ("2026-08-01", "3.23", "5.68981", ("17.9", "16.8", "16.3")),
        ("2026-09-01", "3.23", "5.8272", ("17.4", "16.3", "15.8")),
        ("2026-10-01", "3.24", "5.6898", ("16.6", "15.5", "15")),
        ("2026-11-01", "3.24", "5.6898", ("15.6", "14.5", "14")),
    ),
    "nec_aep_central_small": (
        ("2025-02-01", "5.61", "4.38", ("12.1", "11.8", "11.6")),
        ("2025-03-01", "5.61", "4.06", ("13.5", "13.1", "13")),
        ("2025-04-01", "5.61", "4.06", ("14.2", "13.8", "13.7")),
        ("2025-06-01", "5.61", "4.12", ("15.2", "14.9", "14.7")),
        ("2025-07-01", "5.61", "4.12", ("15.3", "15", "14.8")),
        ("2025-08-01", "5.61", "4.33", ("15.4", "15.1", "14.9")),
        ("2025-09-01", "5.61", "4.43", ("15.1", "14.8", "14.6")),
        ("2026-01-01", "5.66", "4.3", ("13", "12.6", "12.5")),
        ("2026-02-01", "5.66", "3.64", ("12.5", "12.2", "12")),
        ("2026-03-01", "5.66", "3.65", ("13.2", "12.9", "12.7")),
        ("2026-04-01", "5.66", "3.73", ("13.4", "13", "12.9")),
        ("2026-05-01", "5.66", "4.39", ("14.7", "14.4", "14.2")),
        ("2026-06-01", "5.66", "4.39", ("15", "14.7", "14.5")),
        ("2026-07-01", "5.66", "4.39", ("15.2", "14.9", "14.7")),
        ("2026-08-01", "5.65", "4.20", ("15.2", "14.8", "14.7")),
        ("2026-09-01", "5.66", "4.39", ("14.7", "14.4", "14.2")),
        ("2026-10-01", "5.66", "4.27", ("13.9", "13.6", "13.4")),
        ("2026-11-01", "5.66", "4.27", ("12.9", "12.6", "12.4")),
    ),
}


@pytest.mark.parametrize("plan,issue,tdu_base,tdu_energy,expected", [
    (plan, *case) for plan, cases in DISCLOSURES.items() for case in cases
])
def test_nec_recovers_published_aep_central_examples(plan, issue, tdu_base, tdu_energy, expected):
    offer = VARIABLE_OFFERS[plan][issue]
    tiers = (500, 1000, 2000) if plan == "nec_aep_central_res" else (1500, 2500, 3500)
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
    residential = VARIABLE_OFFERS["nec_aep_central_res"]
    small = VARIABLE_OFFERS["nec_aep_central_small"]
    assert residential["2025-10-01"]["bill_end"] == "2025-10-02"
    assert residential["2025-10-03"]["per_kwh"] != residential["2025-10-01"]["per_kwh"]
    for issue in ("2025-05-01", "2025-10-01", "2025-10-03", "2025-11-01", "2025-12-01"):
        assert issue not in small
        assert issue in residential
    assert small["2026-11-01"]["schedule"] == "secondary_le_10_kw"
    assert residential["2026-11-01"]["schedule"] == "residential"
