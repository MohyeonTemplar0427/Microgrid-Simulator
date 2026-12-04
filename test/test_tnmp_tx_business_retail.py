"""Independent checks against Ambit Texas's six TNMP disclosure examples."""
from decimal import Decimal, ROUND_HALF_UP

import pytest

from src.billing.tnmp_tx_business_retail import AMBIT_TNMP_OFFERS, TWELVE, TWENTY_FOUR


@pytest.mark.parametrize("plan,months,expected", [
    (TWELVE, 12, ("20.7", "19.7", "19.7")),
    (TWENTY_FOUR, 24, ("19.3", "18.3", "18.3")),
])
def test_tnmp_ambit_published_demand_examples(plan, months, expected):
    row = AMBIT_TNMP_OFFERS[plan]
    assert row["version"].endswith("_287_1250510")
    assert row["term_months"] == months
    assert row["label_date"] == "2025-05-10"
    assert row["monthly"] == "0.00"
    assert row["schedule"] == "secondary_gt_5_kw"
    assert row["usage_fee_below_kwh"] == 1250 and row["usage_fee_usd"] == "9.99"
    for (kwh, kw), published in zip(((1500, 7), (2500, 11), (3500, 16)), expected):
        delivery = Decimal("24.56") + Decimal(".000961") * kwh + Decimal("13.058096") * kw
        supply = Decimal(row["per_kwh"]) * kwh
        average = (delivery + supply) * 100 / kwh
        assert average.quantize(Decimal(".1"), ROUND_HALF_UP) == Decimal(published)
