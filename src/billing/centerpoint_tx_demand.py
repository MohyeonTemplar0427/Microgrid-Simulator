"""CenterPoint Houston sheet 6.3, non-IDR secondary service greater than 10 kVA."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .centerpoint_tx_delivery import DeliveryRates, cycle_factors, delivery_sources

_START = "2025-01-01"
_ZERO = (_START, "0")
_MONTHLY = {
    "customer_charge": ((_START, "3.00"), ("2025-04-28", "4.14")),
    "metering_charge": ((_START, "7.41"), ("2025-04-28", "9.27")),
}
_PER_KWH = {
    "energy_efficiency_cost_recovery": (
        (_START, ".000538"), ("2025-03-01", ".000720"), ("2026-03-01", ".000930")),
}
# Sheet 6.3 defines distribution billing kVA as the current month's 15-minute NCP.
# The non-IDR TCRF also uses NCP. Retain every nonzero charge or refund separately.
_PER_NCP_KVA = {
    "distribution_system_charge": ((_START, "4.449410"), ("2025-04-28", "4.893378")),
    "nuclear_decommissioning": ((_START, ".001894"), ("2025-04-28", ".001460")),
    "rate_case_expense": (_ZERO, ("2025-04-28", ".008707")),
    "transmission_cost_recovery": (
        (_START, "4.305058"), ("2025-03-01", "3.954936"), ("2025-09-01", "4.298786"),
        ("2026-03-01", "3.611260"), ("2026-09-01", "4.342591")),
    "distribution_cost_recovery": (
        (_START, ".614230"), ("2025-04-28", "0"), ("2025-07-21", ".352562"),
        ("2025-12-07", ".499241"), ("2026-06-01", ".796213"),
        ("2026-09-01", ".794711"), ("2026-09-30", "1.008963")),
    "temporary_emergency_facilities": ((_START, ".504912"), ("2026-08-15", ".133331")),
    "src_adfit_refund": ((_START, "-.029287"), ("2025-02-26", "0")),
    "rate_reduction_credit": (_ZERO, ("2025-08-01", "-.062308"), ("2025-10-01", "0"),
                              ("2025-12-15", "-.062308"), ("2025-12-30", "0")),
    "system_restoration_ii": (_ZERO, ("2025-09-17", ".194520"), ("2026-09-01", ".110774")),
    "adfit_ii": (_ZERO, ("2025-09-17", "-.032687"), ("2026-09-01", "-.003930")),
    "system_restoration_iii": (_ZERO, ("2026-02-26", ".495587")),
    "adfit_iii": (_ZERO, ("2026-02-26", "-.072680")),
    "tc5_refund": (_ZERO, ("2026-05-18", "-.102410")),
}


@dataclass(frozen=True)
class DemandRates(DeliveryRates):
    per_ncp_kva: dict[str, Decimal]


def demand_rates(first: date, last: date, *, bill_date: date) -> DemandRates:
    """Delivery factors for a standard, non-IDR account with a verified month-end read."""
    sources = delivery_sources(first, last, bill_date=bill_date)
    return DemandRates(
        monthly=cycle_factors(_MONTHLY, first, last),
        per_kwh=cycle_factors(_PER_KWH, first, last),
        per_ncp_kva=cycle_factors(_PER_NCP_KVA, first, last),
        sources=sources,
    )
