"""Independent TNMP delivery and NEC supply benchmarks at reference consumption."""
from decimal import Decimal, ROUND_HALF_UP

import numpy as np
import pandas as pd
import pytest

from src.billing.regional import calculate_cycle
from src.billing.tnmp_tx import hypothetical_defaults


# PUCT project 58511, items 13 (November 2025), 55 (August 2026) and 70
# (November 2026). TNMP's rounded residential reference is published for
# 1,000 kWh. The small-commercial reference uses 1,500 kWh and the filed
# monthly and volumetric totals. Supply comes from the separate NEC issues.
@pytest.mark.parametrize("period,bill,plan,fixed,delivery_rate,delivery_reference,energy_price", [
    ("2025-10-01", "2025-11-01", "nec_tnmp_res", "7.85", ".072055", "79.91", ".0741"),
    ("2025-10-01", "2025-11-01", "nec_tnmp_small", "8.36", ".070204", "113.67", ".0741"),
    ("2026-07-01", "2026-08-01", "nec_tnmp_res", "7.85", ".064665", "72.52", ".1008"),
    ("2026-07-01", "2026-08-01", "nec_tnmp_small", "8.36", ".073601", "118.76", ".1008"),
    ("2026-10-01", "2026-11-01", "nec_tnmp_res", "7.56", ".077710", "85.27", ".0778"),
])
def test_regulator_and_retailer_rebill(period, bill, plan, fixed, delivery_rate, delivery_reference, energy_price):
    first = pd.Timestamp(period, tz="America/Chicago")
    index = pd.date_range(first, first + pd.offsets.MonthBegin(1), inclusive="left", freq="15min")
    usage = 1500 if plan == "nec_tnmp_small" else 1000
    # Each occupied quarter-hour imports exactly one kWh and satisfies both classes.
    imports = np.zeros(len(index))
    imports[:usage] = 4
    account = hypothetical_defaults(plan, day=period)
    account["bill_date"] = bill
    result = calculate_cycle("texas_new_mexico_power", index, imports, np.zeros(len(index)), account)
    amounts = {key: Decimal(str(value)) for key, value in result["unrounded_lines"].items()}
    delivery = sum(value for key, value in amounts.items() if key.startswith("tnmp_"))
    assert delivery == Decimal(fixed) + usage * Decimal(delivery_rate)
    assert delivery.quantize(Decimal(".01"), ROUND_HALF_UP) == Decimal(delivery_reference)
    assert amounts["rep_base_charge"] == Decimal("7.50")
    assert amounts["rep_energy"] == usage * Decimal(energy_price)
    rounded = {key: value.quantize(Decimal(".01"), ROUND_HALF_UP) for key, value in amounts.items()}
    assert result["lines"] == {key: float(value) for key, value in rounded.items()}
    assert result["total_usd"] == float(sum(rounded.values()))
    assert result["is_complete_bill"] is False
