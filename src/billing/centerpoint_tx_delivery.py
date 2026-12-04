"""CenterPoint Houston Electric metered delivery, schedules 6.1.1.1.1 and 6.1.1.1.2."""
from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

ARCHIVE = "https://www.centerpointenergy.com/en-us/our-services/rates-tariffs/historical"
_ASSETS = "https://assets.centerpointenergy.com/api/public/content/"
TC5_NOTICE = ("https://www.centerpointenergy.com/en-us/Services/2026%20Market%20Notices/"
              "CNP%20Implementation%20of%20TC5%20Refund%20Effective%20May%2018%2C%202026%20-%20Update.pdf")
# Archive edition, as filed. The March 2026 book also reproduces the February 26 SRC III sheets.
_BOOKS = (
    ("2024-09-08", "tariff-for-retail-delivery-service-9-8-24.pdf?v=ad5ba825"),
    ("2025-02-26", "tariff-for-retail-delivery-service-2-26-25.pdf?v=bdbde32a"),
    ("2025-03-01", "tariff-for-retail-delivery-service-3-01-25.pdf?v=210af3bd"),
    ("2025-04-28", "tariff-for-retail-delivery-service-4-28-25-tariff-for-retail-delivery-service-4-28-25?v=281eacf2"),
    ("2025-07-21", "tariff-for-retail-delivery-service-7-21-2025-tariff-for-retail-delivery-service-7-21-2025.pdf?v=7b2e297c"),
    ("2025-08-01", "tariff-for-retail-delivery-service-8-1-2025.pdf?v=2f9a6124"),
    ("2025-09-01", "tariff-for-retail-delivery-service-9-1-2025.pdf?v=6a50bb87"),
    ("2025-09-17", "tariff-for-retail-delivery-service-9-17-2025.pdf?v=357e8a9c"),
    ("2025-12-07", "tariff-for-retail-delivery-service-12-07-25.pdf?v=8f9ddc29"),
    ("2025-12-15", "tariff-for-retail-delivery-service-12-15-2025-tariff-for-retail-delivery-service-12-15-2025?v=372b3430"),
    ("2025-12-30", "houston-electric-tariff-for-retail-delivery-service-dec-2025.pdf?v=6fc96006"),
    ("2026-03-01", "tariff-for-retail-delivery-service-3-1-2026.pdf?v=fac04b20"),
    ("2026-05-18", "tariff-for-retail-delivery-service-5-18-2026.pdf?v=e08b0dad"),
    ("2026-06-01", "tariff-for-retail-delivery-service-6-1-2026.pdf?v=bc4a039b"),
    ("2026-08-15", "tariff-for-retail-delivery-service-8-15-2026.pdf?v=4acc51dc"),
    ("2026-09-01", "tariff-for-retail-delivery-service-9-1-2026.pdf"),
    ("2026-09-30", "tariff-for-retail-delivery-service-9-30-2026.pdf"),
)
_FIRST, _LAST = "2025-01-01", "2026-10-31"
# Per-line effective date, residential dollars, small secondary dollars.
_MONTHLY = {
    "customer_charge": ((_FIRST, "2.30", "2.26"), ("2025-04-28", "2.11", "2.01")),
    "metering_charge": ((_FIRST, "2.09", "2.32"), ("2025-04-28", "2.79", "2.95")),
}
_ZERO = (_FIRST, "0", "0")
_PER_KWH = {
    "distribution_system_charge": ((_FIRST, ".020314", ".015504"), ("2025-04-28", ".023240", ".017893")),
    "nuclear_decommissioning": ((_FIRST, ".000012", ".000009"), ("2025-04-28", ".000013", ".000006")),
    "rate_case_expense": (_ZERO, ("2025-04-28", ".000048", ".000040")),
    "transmission_cost_recovery": (
        (_FIRST, ".026232", ".013651"), ("2025-03-01", ".015769", ".013142"),
        ("2025-09-01", ".029265", ".012204"), ("2026-03-01", ".016173", ".008417"),
        ("2026-09-01", ".030812", ".011506")),
    "energy_efficiency_cost_recovery": (
        (_FIRST, ".000826", ".003344"), ("2025-03-01", ".000930", ".003119"),
        ("2026-03-01", ".001576", ".004970")),
    "distribution_cost_recovery": (
        (_FIRST, ".003963", ".003781"), ("2025-04-28", "0", "0"),
        ("2025-07-21", ".002216", ".001998"), ("2025-12-07", ".003198", ".002912"),
        ("2026-06-01", ".004944", ".004508"), ("2026-09-01", ".004934", ".004500"),
        ("2026-09-30", ".006137", ".005490")),
    "temporary_emergency_facilities": ((_FIRST, ".002392", ".001403"),
                                      ("2026-08-15", ".000742", ".000378")),
    "src_adfit_refund": ((_FIRST, "-.000230", "-.000396"), ("2025-02-26", "0", "0")),
    "rate_reduction_credit": (_ZERO, ("2025-08-01", "-.000215", "-.000334"), ("2025-10-01", "0", "0"),
                              ("2025-12-15", "-.000215", "-.000334"), ("2025-12-30", "0", "0")),
    "system_restoration_ii": (_ZERO, ("2025-09-17", ".001110", ".001101"),
                              ("2026-09-01", ".000636", ".000627")),
    "adfit_ii": (_ZERO, ("2025-09-17", "-.000187", "-.000185"), ("2026-09-01", "-.000023", "-.000023")),
    "system_restoration_iii": (_ZERO, ("2026-02-26", ".002848", ".002842")),
    "adfit_iii": (_ZERO, ("2026-02-26", "-.000418", "-.000417")),
    "tc5_refund": (_ZERO, ("2026-05-18", "-.000278", "-.000329")),
}
# These changes apply to scheduled meter reads. Other intra-cycle changes
# need independent allocation evidence before the affected month can be billed.
_READ_DATE_CHANGES = {"distribution_cost_recovery", "transmission_cost_recovery",
                      "temporary_emergency_facilities", "tc5_refund"}


@dataclass(frozen=True)
class DeliveryRates:
    monthly: dict[str, Decimal]
    per_kwh: dict[str, Decimal]
    sources: tuple[str, ...]


def delivery_sources(first: date, last: date, *, bill_date: date) -> tuple[str, ...]:
    """Check the shared Houston cycle, then identify its controlling tariff and read notice."""
    if (type(first) is not date or type(last) is not date or first.day != 1 or
            last != first.replace(day=monthrange(first.year, first.month)[1]) or
            type(bill_date) is not date or bill_date != last):
        raise ValueError("Houston delivery needs a complete calendar cycle with a documented final-day scheduled read and invoice.")
    start, end = first.isoformat(), last.isoformat()
    if not _FIRST <= start <= end <= _LAST:
        raise ValueError("Dates outside verified Houston delivery coverage.")
    book = next(pdf for effective, pdf in reversed(_BOOKS) if effective <= end)
    sources = (_ASSETS + book,)
    if start < "2026-05-18" <= end:
        sources += (TC5_NOTICE,)
    return sources


def cycle_factors(table, first: date, last: date, column: int = 1) -> dict[str, Decimal]:
    """Select factors by their own effective dates and reject unverified mixed cycles."""
    start, end = first.isoformat(), last.isoformat()
    result = {}
    for name, changes in table.items():
        row = next(r for r in reversed(changes) if r[0] <= end)
        if start < row[0] and name not in _READ_DATE_CHANGES:
            raise ValueError(f"Unverified Houston mid-cycle allocation for {name} on {row[0]}.")
        result[name] = Decimal(row[column])
    return result


def delivery_rates(schedule: str, first: date, last: date, *, bill_date: date) -> DeliveryRates:
    """Full monthly charges, ordinary meter, scheduled read and delivery invoice on the final day."""
    if schedule not in ("residential", "secondary_le_10_kva"):
        raise ValueError("Unverified Houston delivery schedule.")
    sources = delivery_sources(first, last, bill_date=bill_date)
    column = 1 if schedule == "residential" else 2
    return DeliveryRates(cycle_factors(_MONTHLY, first, last, column),
                         cycle_factors(_PER_KWH, first, last, column), sources)
