"""TNMP NCP rates and the 25% load-factor and 20 kW ratchet exceptions."""
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

import cvxpy as cp
import pandas as pd
import pytest

from src.billing.regional_math import BillingMath
from src.billing.tnmp_tx_delivery import delivery_bill_date
from src.billing.tnmp_tx_demand import billed_demand, demand_rates

D = Decimal


def rates(month, lf=.5):
    first = date.fromisoformat(month + "-01")
    last = first.replace(day=monthrange(first.year, first.month)[1])
    return demand_rates(first, last, bill_date=delivery_bill_date(last), annual_load_factor=lf)


@pytest.mark.parametrize("month,expected", [
    ("2025-01", ("24.56", ".000933", "5.193432", "8.313453")),
    ("2025-03", ("24.56", ".000961", "4.744643", "8.313453")),
    ("2025-06", ("24.56", ".000961", "4.744643", "9.248258")),
    ("2025-10", ("24.56", ".000961", "5.600344", "9.248258")),
    ("2025-12", ("24.56", ".000961", "5.600344", "9.269874")),
    ("2026-03", ("24.56", ".001561", "5.600344", "9.269874")),
    ("2026-04", ("24.56", ".001561", "5.710947", "9.269874")),
    ("2026-07", ("24.56", ".001561", "5.710947", "9.269874")),
    ("2026-09", ("17.66", ".001561", "6.257382", "9.296558")),
])
def test_filed_charge_units(month, expected):
    r = rates(month)
    actual = [sum(row.values()) for row in (r.monthly, r.per_kwh, r.per_ncp_kw, r.per_billing_kw)]
    assert actual == list(map(D, expected))
    assert r.sources and all(s.startswith("https://") for s in r.sources)


@pytest.mark.parametrize("month,expected", [
    ("2025-10", "351.168384"), ("2026-03", "354.087168"),
    ("2026-07", "356.078022"), ("2026-10", "359.654268"),
])
def test_reference_delivery_with_different_actual_and_billed_kw(month, expected):
    r = rates(month)
    billed = billed_demand(D(18), [30] + [18] * 10, .5, None)
    value = (sum(r.monthly.values()) + 4000 * sum(r.per_kwh.values())
             + 18 * sum(r.per_ncp_kw.values()) + billed * sum(r.per_billing_kw.values()))
    assert value == D(expected)


@pytest.mark.parametrize("annual,prior,current,expected", [
    (.25, 40, 12, 12), (.250001, 40, 12, 32), (.5, 20, 12, 12),
    (.5, 20.01, 12, 16.008), (.7, 20, 21, 21), (.3, 30, 30, 30),
])
def test_tariff_exemptions_and_numeric_symbolic_agreement(annual, prior, current, expected):
    idx = pd.date_range("2026-01-01", periods=3, freq="15min", tz="America/Chicago")
    m = BillingMath(idx)
    series = [prior] * 11
    assert billed_demand(current, series, annual, m) == pytest.approx(expected)
    sm = BillingMath(idx, convex=True, power_bound=50)
    symbolic = cp.Variable(nonneg=True)
    sm.register(symbolic, 0, 50)
    expr = billed_demand(symbolic, series, annual, sm)
    symbolic.value = current
    assert expr.value == pytest.approx(expected)
    r = rates("2025-10", annual)
    assert r.per_billing_kw["distribution_system_charge"] == D("7.0585" if annual <= .25 else "5.7256")


@pytest.mark.parametrize("invalid", [None, False, -0.1, 0, 1.01, float("nan"), float("inf")])
def test_load_factor_requires_documented_fraction(invalid):
    with pytest.raises(ValueError, match="load factor"):
        rates("2026-03", invalid)


@pytest.mark.parametrize("bad", [[18] * 10, [700] * 11, [float("nan")] * 11, [True] * 11])
def test_invalid_opening_peaks(bad):
    with pytest.raises(ValueError, match="eleven"):
        billed_demand(D(18), bad, .5, None)


@pytest.mark.parametrize("month", ["2025-02", "2025-08", "2026-02", "2026-08", "2026-11", "2026-12"])
def test_unverified_original_delivery_cycle_rejected(month):
    with pytest.raises(ValueError):
        rates(month)


def test_reject_incomplete_cycle_or_wrong_invoice():
    f, l = date(2025, 12, 1), date(2025, 12, 31)
    for start, bill in [(f, l), (f, l + timedelta(days=1)), (f + timedelta(days=1), delivery_bill_date(l))]:
        with pytest.raises(ValueError):
            demand_rates(start, l, bill_date=bill, annual_load_factor=.3)
