"""Oncor sheet 1.3, ordinary NCP-billed secondary premises."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .oncor_tx_delivery import DeliveryRates, calendar_rates, delivery_sources

_START = date(2025, 1, 1)
_NEW_BASE = date(2026, 6, 1)


@dataclass(frozen=True)
class SecondaryRates(DeliveryRates):
    per_ncp_kw: dict[str, Decimal]
    per_ratchet_kw: dict[str, Decimal]
    distribution_tiers: tuple[Decimal, ...]


# NCP is the maximum metered 15-minute kW during this billing month. The
# standard distribution charge in this band uses NCP. The enumerated riders
# use max(NCP, 80% of the highest NCP in the preceding 11 billing months).
_MONTHLY = {
    "customer_charge": ((_START, "11.13"), (_NEW_BASE, "24.00")),
    "metering_charge": ((_START, "21.30"), (_NEW_BASE, "20.99")),
}
_PER_KWH = {
    "energy_efficiency_cost_recovery": (
        (_START, ".000407"), (date(2025, 3, 1), ".000223"), (date(2026, 3, 1), ".000546")),
}
_PER_NCP = {
    "distribution_system_charge": ((_START, "5.121040"), (_NEW_BASE, "6.931363")),
    "transmission_cost_recovery": (
        (_START, "4.959012"), (date(2025, 3, 1), "4.675281"),
        (date(2025, 9, 1), "5.114972"), (date(2026, 8, 1), "5.022675"),
        (date(2026, 10, 4), "4.606104")),
    # Sheet 6.7 specifies distribution system billing kW. Sheet 1.3's
    # separate rider-ratchet list does not include the interim surcharge.
    "interim_surcharge": ((_START, "0"), (date(2026, 8, 1), ".997891")),
}
_PER_RATCHET = {
    "nuclear_decommissioning": ((_START, ".045"), (date(2025, 12, 15), "0")),
    "distribution_cost_recovery": (
        (_START, ".819305"), (date(2025, 5, 10), "1.036859"),
        (_NEW_BASE, "0"), (date(2026, 10, 4), "1.068522")),
    "rate_case_expense": (
        (_START, ".012192"), (date(2025, 2, 24), "0"), (_NEW_BASE, ".016827")),
    "mobile_generation": (
        (_START, "0"), (date(2025, 12, 1), ".156662"), (date(2026, 1, 1), "0")),
}

# Sheet 1.3, p. 1: price for a current NCP over 20 kW, per distribution
# billing kW. Keep the gaps between filed percentage ranges explicit.
_LOAD_FACTOR_BANDS = ((0, .10), (.11, .15), (.16, .20), (.21, .25), (.26, 1))
_OLD_TIERS = ("7.144928", "6.401242", "6.141092", "5.969330", "5.121040")
_NEW_TIERS = ("9.831092", "8.924995", "8.590196", "8.318122", "6.931363")


def distribution_rate(rates, current_ncp_kw, annual_load_factor):
    if current_ncp_kw <= 20:
        return rates.per_ncp_kw["distribution_system_charge"]
    for (low, high), rate in zip(_LOAD_FACTOR_BANDS, rates.distribution_tiers):
        if low <= annual_load_factor <= high:
            return rate
    raise ValueError("Oncor's annual load factor falls between filed distribution price bands. "
                     "Supply the utility-assigned billing factor for this year.")


def secondary_rate_sheet(effective_on: date) -> SecondaryRates:
    """Dated delivery factors for the verified NCP subset, before allocation."""
    sources = delivery_sources(effective_on)

    def rates(table):
        return {name: Decimal(next(value for since, value in reversed(history)
                                   if since <= effective_on)) for name, history in table.items()}

    tiers = _NEW_TIERS if effective_on >= _NEW_BASE else _OLD_TIERS
    return SecondaryRates(monthly=rates(_MONTHLY), per_kwh=rates(_PER_KWH), sources=sources,
                          per_ncp_kw=rates(_PER_NCP), per_ratchet_kw=rates(_PER_RATCHET),
                          distribution_tiers=tuple(map(Decimal, tiers)))


def secondary_rates(cycle_start: date, cycle_end: date, *, bill_date: date | None = None) -> SecondaryRates:
    """Complete calendar-month delivery rates for an independently eligible account."""
    return calendar_rates(secondary_rate_sheet, cycle_start, cycle_end, bill_date=bill_date)
