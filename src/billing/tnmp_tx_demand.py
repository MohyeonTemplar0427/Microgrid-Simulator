"""TNMP §6.1.1.1.3, standard company-metered non-IDR secondary demand service."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from numbers import Real

from .tnmp_tx_delivery import DeliveryRates, delivery_sources

_START = date(2025, 1, 1)
_NEW_BASE = date(2026, 9, 13)
_TCRF = (
    (_START, "5.193432"), (date(2025, 3, 1), "4.744643"),
    (date(2025, 9, 1), "5.600344"), (date(2026, 4, 11), "5.710947"),
    (date(2026, 9, 1), "6.065473"),
)
_EECRF = (
    (_START, ".000933"), (date(2025, 3, 1), ".000961"), (date(2026, 3, 1), ".001561"),
)
_DCRF = (
    (_START, "2.587853"), (date(2025, 6, 29), "3.522658"),
    (date(2025, 12, 29), "3.544274"), (_NEW_BASE, "0"),
)


@dataclass(frozen=True)
class DemandRates(DeliveryRates):
    per_ncp_kw: dict[str, Decimal]
    per_billing_kw: dict[str, Decimal]


def _validate_factor(factor):
    if (isinstance(factor, bool) or not isinstance(factor, (Real, Decimal))
            or not Decimal(str(factor)).is_finite() or not 0 < factor <= 1):
        raise ValueError("Provide TNMP's assigned annual load factor as a positive fraction at most 1.")


def billed_demand(actual, prior_peaks, annual_load_factor, math):
    """Distribution billing demand for a non-seasonal commercial premise without PF adjustment."""
    _validate_factor(annual_load_factor)
    if (not isinstance(prior_peaks, (list, tuple)) or len(prior_peaks) != 11
            or any(isinstance(kw, bool) or not isinstance(kw, (Real, Decimal))
                   or not Decimal(str(kw)).is_finite() or not 0 <= kw < 700 for kw in prior_peaks)):
        raise ValueError("Provide the previous eleven monthly NCP readings in kW for this non-4CP account.")
    prior_max = max(prior_peaks)
    if annual_load_factor <= .25 or prior_max <= 20:
        # If current demand alone exceeds 20 kW, 80% of the prior maximum cannot bind.
        return actual
    floor = Decimal(".8") * Decimal(str(prior_max))
    if isinstance(actual, Decimal):
        return max(actual, floor)
    return math.maximum(actual, float(floor))


def demand_rates(first: date, last: date, *, bill_date: date, annual_load_factor) -> DemandRates:
    """Delivery-only coefficients for a verified cycle 99 invoice and annual load-factor band."""
    _validate_factor(annual_load_factor)
    sources = delivery_sources(first, last, bill_date=bill_date)
    new_base = bill_date >= _NEW_BASE

    def effective(history, day):
        return Decimal(next(value for since, value in reversed(history) if since <= day))

    return DemandRates(
        monthly={"customer_charge": Decimal("2.45" if new_base else "3.60"),
                 "metering_charge": Decimal("15.21" if new_base else "20.96")},
        per_kwh={"energy_efficiency_cost_recovery": effective(_EECRF, bill_date)},
        per_ncp_kw={
            "transmission_cost_recovery": effective(_TCRF, last),
            "hurricane_cost_recovery": Decimal(".191909" if new_base else "0"),
        },
        per_billing_kw={
            # At LF <=25%, billing kW equals actual kW under the ratchet exemption.
            "distribution_system_charge": (Decimal("9.522580" if new_base else "7.0585")
                                          if annual_load_factor <= .25
                                          else Decimal("9.262411" if new_base else "5.7256")),
            "distribution_cost_recovery": effective(_DCRF, bill_date),
            "rate_case_expense": Decimal(".034147" if new_base else "0"),
        },
        sources=sources,
    )
