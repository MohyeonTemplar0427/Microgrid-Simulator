"""Oncor sheet 1.3 annual load-factor tiers and Ambit demand-billed contracts."""
from datetime import date
from decimal import Decimal

import cvxpy as cp
import numpy as np
import pytest

from src.billing import oncor_tx as model
from src.billing.oncor_tx_secondary import distribution_rate, secondary_rate_sheet
from src.billing.regional import calculate_cycle
from src.billing.regional_math import BillingMath
from test_oncor_tx import DEMAND_PLAN, month


@pytest.mark.parametrize("day,expected", [
    ("2026-05-31", ["7.144928", "6.401242", "6.141092", "5.969330", "5.121040"]),
    ("2026-06-01", ["9.831092", "8.924995", "8.590196", "8.318122", "6.931363"]),
])
def test_all_filed_percentage_bands_and_20_kw_crossing(day, expected):
    rates = secondary_rate_sheet(date.fromisoformat(day))
    for (low, high), price in zip(((0,.10),(.11,.15),(.16,.20),(.21,.25),(.26,1)), expected):
        for factor in (low, high):
            assert distribution_rate(rates, 20.001, factor) == Decimal(price)
            assert distribution_rate(rates, 20, factor) == Decimal(expected[-1])
    for between in (.105, .155, .205, .255):
        with pytest.raises(ValueError, match="between filed"):
            distribution_rate(rates, 21, between)


@pytest.mark.parametrize("day,subtotal,distribution,transmission,interim,rider_kw", [
    ("2025-09-01", 581.89, 184.23, 153.45, 0, 36),
    ("2026-10-01", 681.02, 249.53, 138.18, 35.92, 36),
])
def test_independent_1500_kwh_30_kw_45_kw_history_benchmarks(day, subtotal, distribution, transmission, interim, rider_kw):
    idx = month(day)
    a = model.hypothetical_defaults(DEMAND_PLAN, day=day)
    imports = np.zeros(len(idx))
    imports[:200] = 30
    bill = calculate_cycle(model.UTILITY, idx, imports, np.zeros(len(idx)), a)
    assert bill["total_usd"] == subtotal
    assert bill["lines"]["oncor_distribution_system_charge"] == distribution
    assert bill["lines"]["oncor_transmission_cost_recovery"] == transmission
    assert bill["lines"]["oncor_interim_surcharge"] == interim
    m = bill["metrics"]
    assert m["rider_billing_kw"] == rider_kw
    assert m["distribution_billing_kw"] == (30 if idx[0].year == 2025 else 36)
    assert bill["next_state"]["prior_ncp_kw"] == [45.] * 10 + [30.]
    symbolic = model.charge_lines(idx, cp.Constant(imports), cp.Constant(np.zeros(len(idx))), a,
                                  math=BillingMath(idx, convex=True, power_bound=50))
    assert {k:float(getattr(v, "value", v)) for k,v in symbolic["lines"].items()} == pytest.approx(bill["unrounded_lines"])


@pytest.mark.parametrize("previous,actual,factor,billed,price", [
    (20, 30, .18, 30, 8.590196), (45, 20, .18, 20, 6.931363),
    (45, 20, .40, 36, 6.931363), (45, 30, .25, 30, 8.318122),
    (45, 30, .26, 36, 6.931363), (49.999, 49.999, .10, 49.999, 9.831092),
])
def test_current_ncp_selects_price_but_prior_history_controls_quantity(previous, actual, factor, billed, price):
    idx = month("2026-08-01")
    a = model.hypothetical_defaults(DEMAND_PLAN, day="2026-08-01")
    a.update(prior_ncp_kw=[previous] * 11, annual_load_factors={"2026":factor})
    bill = calculate_cycle(model.UTILITY, idx, np.full(len(idx), actual), np.zeros(len(idx)), a)
    assert bill["metrics"]["distribution_billing_kw"] == pytest.approx(billed)
    assert bill["metrics"]["distribution_usd_per_kw"] == price
    assert bill["unrounded_lines"]["oncor_distribution_system_charge"] == pytest.approx(price * billed)
    assert bill["unrounded_lines"]["oncor_interim_surcharge"] == pytest.approx(.997891 * billed)


@pytest.mark.parametrize("edits,peak", [
    ({"annual_load_factors":{}}, 30), ({"annual_load_factors":{"2025":.25}}, 30),
    ({"annual_load_factors":{"2026":True}}, 30), ({"annual_load_factors":{"2026":float("nan")}}, 30),
    ({"annual_load_factors":{"2026":.255}}, 30), ({"load_factor_source":""}, 30),
    ({"prior_max_kw":50}, 30), ({"prior_max_kw":None}, 30), ({"prior_ncp_kw":[50]*11}, 30),
    ({}, 50), ({"annual_load_factors":{}, "prior_ncp_kw":[18]*11}, 20.001),
])
def test_higher_band_evidence_and_strict_ambit_limit(edits, peak):
    idx = month("2026-08-01")
    a = model.hypothetical_defaults(DEMAND_PLAN, day="2026-08-01")
    with pytest.raises(ValueError):
        calculate_cycle(model.UTILITY, idx, np.full(len(idx), peak), np.zeros(len(idx)), {**a, **edits})
