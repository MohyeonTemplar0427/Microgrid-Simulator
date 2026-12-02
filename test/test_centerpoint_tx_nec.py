"""Published Houston NEC EFL and bill-date history comparisons (cents/kWh)."""
from calendar import monthrange
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

import pytest

from src.billing.centerpoint_tx_nec import VARIABLE_OFFERS


# Each issue's illustrative TDU monthly dollars, TDU cents/kWh, and three
# average prices as printed in both the qualified EFL and NEC's bill history.
DISCLOSURES = {
    "nec_houston_res": (
        ("2025-02-01", "4.39", "5.35", ("14.6", "13.4", "12.8")),
        ("2025-03-01", "4.39", "4.32", ("15.2", "14", "13.4")),
        ("2025-04-01", "4.39", "4.34", ("15.9", "14.8", "14.2")),
        ("2025-05-01", "4.90", "4.22", ("16.3", "15.1", "14.5")),
        ("2025-06-01", "4.90", "4.24", ("16.9", "15.7", "15.1")),
        ("2025-07-01", "4.90", "4.46", ("17.3", "16", "15.4")),
        ("2025-08-01", "4.90", "4.24", ("16.9", "15.7", "15.1")),
        ("2025-09-01", "4.90", "5.79", ("18.1", "16.9", "16.2")),
        ("2025-11-01", "4.90", "5.88", ("15.8", "14.5", "13.9")),
        ("2026-01-01", "4.90", "5.98", ("16.3", "15", "14.4")),
        ("2026-03-01", "4.90", "5.00", ("16.2", "14.9", "14.3")),
        ("2026-04-01", "4.90", "4.98", ("16.2", "15", "14.4")),
        ("2026-05-01", "4.90", "4.98", ("16.9", "15.7", "15")),
        ("2026-06-01", "4.90", "5.15", ("17.4", "16.1", "15.5")),
        ("2026-07-01", "4.90", "5.15", ("17.6", "16.3", "15.7")),
        ("2026-10-01", "4.90", "6.53", ("17.8", "16.6", "15.9")),
    ),
    "nec_houston_small": (
        ("2025-02-01", "4.58", "3.73", ("11.4", "11.1", "11.0")),
        ("2025-03-01", "4.58", "3.656", ("13", "12.7", "12.5")),
        ("2025-04-01", "4.58", "3.696", ("13.7", "13.4", "13.3")),
        ("2025-05-01", "4.96", "3.527", ("14", "13.7", "13.5")),
        ("2025-06-01", "4.96", "3.560", ("14.6", "14.3", "14.1")),
        ("2025-07-01", "4.96", "3.560", ("14.7", "14.4", "14.2")),
        ("2025-08-01", "4.96", "3.560", ("14.6", "14.3", "14.1")),
        ("2025-09-01", "4.96", "3.433", ("14.1", "13.8", "13.6")),
        ("2025-10-01", "4.96", "3.558", ("12.8", "12.5", "12.3")),
        ("2025-10-03", "4.96", "3.558", ("12.2", "11.9", "11.7")),
        ("2025-11-01", "4.96", "3.525", ("11.8", "11.4", "11.3")),
        ("2025-12-01", "4.96", "3.525", ("11.3", "10.9", "10.8")),
        ("2026-01-01", "4.96", "3.525", ("12.2", "11.8", "11.7")),
        ("2026-03-01", "4.96", "3.649", ("13.2", "12.8", "12.7")),
        ("2026-05-01", "4.96", "3.615", ("13.9", "13.6", "13.4")),
        ("2026-06-01", "4.96", "3.616", ("14.2", "13.9", "13.7")),
        ("2026-07-01", "4.96", "3.616", ("14.4", "14.1", "13.9")),
        ("2026-08-01", "4.96", "3.616", ("14.5", "14.2", "14.1")),
    ),
}


@pytest.mark.parametrize("plan,issue,tdu_base,tdu_energy,expected", [
    (plan, *case) for plan, cases in DISCLOSURES.items() for case in cases
])
def test_nec_recovers_published_houston_examples(plan, issue, tdu_base, tdu_energy, expected):
    offer = VARIABLE_OFFERS[plan][issue]
    tiers = (500, 1000, 2000) if plan == "nec_houston_res" else (1500, 2500, 3500)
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
        assert "2026-02-01" not in rates
        assert "2026-09-01" not in rates
        assert "2026-11-01" not in rates
    small = VARIABLE_OFFERS["nec_houston_small"]
    assert small["2025-10-01"]["bill_end"] == "2025-10-02"
    assert small["2025-10-01"]["per_kwh"] != small["2025-10-03"]["per_kwh"]
    assert "2025-10-01" not in VARIABLE_OFFERS["nec_houston_res"]
    assert "2026-04-01" not in small
    assert "2026-04-01" in VARIABLE_OFFERS["nec_houston_res"]
