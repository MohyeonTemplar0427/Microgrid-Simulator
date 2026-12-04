"""AEP Texas Central §6.1.1.1.3, ordinary secondary NCP delivery above 10 kW."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .aep_tx_central_delivery import DeliveryRates, delivery_sources, income_tax_refund_fraction


@dataclass(frozen=True)
class DemandRates(DeliveryRates):
    per_ncp_kw: dict[str, Decimal]
    per_billing_kw: dict[str, Decimal]


_FIRST = "2025-01-01"
_ENERGY = {
    "energy_efficiency_cost_recovery": (
        (_FIRST, ".000902"), ("2025-03-01", ".000670"), ("2026-03-01", ".000743")),
    "rate_case_expense": ((_FIRST, ".0000633"), ("2025-09-22", "0")),
}
_NCP = {
    "distribution_system_charge": ((_FIRST, "7.148"),),
    "transmission_cost_recovery": (
        (_FIRST, "4.587271"), ("2025-03-01", "4.314666"), ("2025-09-01", "4.375157"),
        ("2026-03-20", "4.148935"), ("2026-09-29", "4.139791")),
    "distribution_cost_recovery": (
        ("2025-01-30", ".229231"), ("2025-08-04", ".550016"),
        ("2026-03-20", ".859422"), ("2026-09-29", ".735577")),
    # The one-month 2026 RAR reconciliation has no verified cycle-31 allocation.
    "regulatory_asset_recovery": ((_FIRST, ".052535"), ("2025-07-22", "0")),
    "mobile_temporary_emergency_facilities": (
        (_FIRST, ".22171"), ("2025-09-01", ".22810"), ("2026-09-01", ".17253")),
}
_RATCHETED = {
    "transition_charge_3": ((_FIRST, "0"), ("2026-01-30", "-.574924"), ("2026-04-30", "0")),
    "system_restoration_charge": (
        (_FIRST, ".225180"), ("2025-05-30", ".348575"), ("2025-08-28", ".265218"),
        ("2026-04-30", ".422174"), ("2026-08-28", ".347697")),
    "adfit_credit": ((_FIRST, "-.012576"), ("2025-08-28", "-.013764"), ("2026-08-28", "-.016619")),
}


def _effective(components, end):
    return {key: Decimal(next(value for start, value in reversed(history) if start <= end))
            for key, history in components.items()}


def demand_rates(first: date, last: date, *, bill_date: date, billing_month: date) -> DemandRates:
    """Price original Central company-metered §6.1.1.1.3 service on a confirmed cycle 31."""
    sources = delivery_sources(first, last, bill_date=bill_date, billing_month=billing_month)
    end = bill_date.isoformat()
    ratcheted = _effective(_RATCHETED, end)
    ratcheted["nuclear_decommissioning"] = Decimal(".046998" if billing_month.month == 6 else "0")
    return DemandRates(
        monthly={"customer_charge": Decimal("2.28"), "metering_charge": Decimal("19.72")},
        per_kwh=_effective(_ENERGY, end),
        per_ncp_kw=_effective(_NCP, end),
        per_billing_kw=ratcheted,
        sources=sources,
        income_tax_refund_fraction=income_tax_refund_fraction(bill_date),
    )
