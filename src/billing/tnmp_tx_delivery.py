"""TNMP recurring delivery charges for ordinary, company-metered cycle 99 service."""
from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

ARCHIVE = "https://tnmp.com/customers/rates/prior-tariffs"
CALENDARS = "https://tnmp.com/retail-providers/meter-reading-schedules"
_PDF = "https://tnmp.com/sites/default/files/inline-images/TNMP%20Retail%20Tariff%20%28"
_PUCT = "https://interchange.puc.texas.gov/Documents/"
_FIRST = date(2025, 1, 1)
_LAST = date(2026, 11, 30)
_BOOKS = (
    (_FIRST, _PDF + "20250109%29_0.pdf"),
    (date(2025, 6, 29), _PDF + "20250629%29_0.pdf"),
    (date(2025, 9, 1), _PDF + "20250901%29_0.pdf"),
    (date(2025, 12, 29), _PDF + "20251229%29_0.pdf"),
    (date(2026, 4, 11), _PDF + "20260411%29.pdf"),
    (date(2026, 9, 13), _PDF + "20261201%29.pdf"),
)
# All entries give dollars for Residential / Secondary <=5 kW, as originally billed.
# The historical DCRF table mislabels the small-class unit. Its operative rate sheet uses kWh.
_BASE_CHANGE = date(2026, 9, 13)
_MONTHLY = {
    "customer_charge": ((_FIRST, "1.13", ".74"), (_BASE_CHANGE, "1.70", "1.75")),
    "metering_charge": ((_FIRST, "6.72", "7.62"), (_BASE_CHANGE, "5.86", "6.40")),
}
_PER_KWH = {
    "distribution_system_charge": ((_FIRST, ".025670", ".042580"), (_BASE_CHANGE, ".046020", ".002980")),
    "transmission_cost_recovery": (
        (_FIRST, ".024358", ".006780"), (date(2025, 3, 1), ".017174", ".007015"),
        (date(2025, 9, 1), ".027703", ".008822"), (date(2026, 4, 11), ".019629", ".008008"),
        (date(2026, 9, 1), ".028986", ".007286")),
    "energy_efficiency_cost_recovery": (
        (_FIRST, ".001170", "-.002289"), (date(2025, 3, 1), ".001273", "-.001871"),
        (date(2026, 3, 1), ".001642", ".001897")),
    "distribution_cost_recovery": (
        (_FIRST, ".012937", ".014474"), (date(2025, 6, 29), ".017409", ".020673"),
        (date(2025, 12, 29), ".017724", ".021116"), (_BASE_CHANGE, "0", "0")),
    "hurricane_cost_recovery": ((_FIRST, "0", "0"), (_BASE_CHANGE, ".000882", ".000591")),
    "rate_case_expense": ((_FIRST, "0", "0"), (_BASE_CHANGE, ".000180", ".000114")),
}


@dataclass(frozen=True)
class DeliveryRates:
    monthly: dict[str, Decimal]
    per_kwh: dict[str, Decimal]
    sources: tuple[str, ...]


def delivery_bill_date(last: date) -> date:
    """Scheduled invoice for a TNMP cycle 99 month-end reading in the reviewed calendars."""
    if type(last) is not date or last.year not in (2025, 2026) or last.day != monthrange(last.year, last.month)[1]:
        raise ValueError("TNMP cycle 99 requires a documented 2025–2026 calendar month-end read.")
    return last + timedelta(days=2 if last.month == 12 else 1)


def delivery_sources(first: date, last: date, *, bill_date: date) -> tuple[str, ...]:
    """Check the original cycle 99 invoice and resolve its contemporaneous tariff and calendar."""
    if (type(first) is not date or type(last) is not date or first.day != 1 or
            last != first.replace(day=monthrange(first.year, first.month)[1])):
        raise ValueError("TNMP delivery requires one complete calendar month on cycle 99.")
    if not _FIRST <= first <= last <= _LAST:
        raise ValueError("Dates outside verified TNMP historical delivery coverage.")
    if type(bill_date) is not date or bill_date != delivery_bill_date(last):
        raise ValueError("TNMP requires the documented cycle 99 delivery invoice date.")
    if first.month == 2:
        raise ValueError("Unverified TNMP cycle 99 EECRF allocation across the February read and March invoice.")
    if first.month == 8:
        raise ValueError("Unverified TNMP TCRF allocation across the August read and September invoice.")
    if first == date(2026, 11, 1):
        raise ValueError("Unverified TNMP Rider IS allocation across the November read and December invoice.")

    book = next(url for effective, url in reversed(_BOOKS) if effective <= bill_date)
    sources = [book, CALENDARS]
    if last >= date(2025, 6, 29):
        sources.append(_PUCT + ("57816_29_1499268.PDF" if last < date(2025, 12, 29) else "58468_45_1558173.PDF"))
    if date(2026, 3, 1) <= last < date(2026, 9, 1):
        sources.extend((_PDF + "20260411%29.pdf", _PUCT + "59009_40_1664150.PDF"))
    if first == date(2026, 3, 1):
        sources.append("https://interchange.puc.texas.gov/search/documents/?controlNumber=58511&itemNumber=37")
    if last >= _BASE_CHANGE:
        sources.append("https://interchange.puc.texas.gov/search/documents/?controlNumber=58964&itemNumber=621")
    return tuple(dict.fromkeys(sources))


def delivery_rates(schedule: str, first: date, last: date, *, bill_date: date) -> DeliveryRates:
    """Return ordinary recurring delivery factors for a documented, original cycle 99 invoice."""
    if schedule not in ("residential", "secondary_le_5_kw"):
        raise ValueError("Unverified TNMP delivery schedule.")
    sources = delivery_sources(first, last, bill_date=bill_date)
    column = 1 if schedule == "residential" else 2

    def values(table):
        rates = {}
        for key, rows in table.items():
            # Docket 59009 ties the spring 2026 TCRF to scheduled reads. For
            # other transitions the blocked cycles above avoid unresolved clocks.
            effective_on = last if key == "transmission_cost_recovery" and first.year == 2026 else bill_date
            rates[key] = Decimal(next(row[column] for row in reversed(rows) if row[0] <= effective_on))
        return rates

    return DeliveryRates(values(_MONTHLY), values(_PER_KWH), sources)
