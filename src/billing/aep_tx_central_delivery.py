"""AEP Texas Central ordinary, full-month delivery charges for an assigned cycle 31."""
from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

ARCHIVE = "https://www.aeptexas.com/company/about/rates/"
_BOOK = "https://www.aeptexas.com/lib/docs/ratesandtariffs/Texas/"
_WAYBACK = "https://web.archive.org/web/"
_JAN25 = _WAYBACK + "20250215122312id_/" + _BOOK + "AEP_TEXAS_TARIFF_Eff_Jan-30-2025.pdf"
_MAR25 = _WAYBACK + "20250401172051id_/" + _BOOK + "AEP_TEXAS_TARIFF_Effective_March-1-2025.pdf"
_SEP25 = _WAYBACK + "20250903002353id_/" + _BOOK + "AEP_TEXAS_TARIFF_Eff_September-1-2025.pdf"
_SEP26 = _BOOK + "AEP_TEXAS_TARIFF_Eff_Sept_29_2026_RAR_ITR.pdf"
_NOV26 = _BOOK + "AEP_TEXAS_TARIFF_Eff_Nov_6-2026-TC3.pdf"
_PUCT = "https://interchange.puc.texas.gov/Documents/"
_BASE = _PUCT + "56165_433_1437050.PDF"
_MAR26 = _PUCT + "58315_146_1639093.PDF"
_FINAL26 = _PUCT + "58315_163_1691508.PDF"
_RIDER_ORDER = _PUCT + "59398_16_1664198.PDF"
_TC3_CLOSE = _PUCT + "58549_17_1688743.PDF"
_SECURITIZATION = "https://docs.aep.com/docs/investors/securitizations/TexasRestoration/"
_SRC_MAY25 = _SECURITIZATION + "2025/2025_Interim_True-Up_Filing.pdf"
_SRC_AUG25 = _SECURITIZATION + "2025/2025_Annual_True-Up_Filing.pdf"
_SRC_APR26 = _SECURITIZATION + "2026/April_2026_AEPTX_Interim_TrueUp_SRC_Filing_Package.pdf"
_SRC_AUG26 = _SECURITIZATION + "2026/2026_Annual_True-Up_Filing.pdf"
_CALENDAR = "https://www.aeptexas.com/lib/docs/company/about/choice/TexasMeterReadingSchedule{}.xls"

# Dollar rate on the final-day delivery invoice for each ordinary rate class.
# NDC uses the assigned billing month. ITR is a fraction of a single base-rate subtotal.
_FIRST = "2025-01-01"
_ZERO = (_FIRST, "0", "0")
_RATES = {
    "distribution_system_charge": ((_FIRST, ".032966", ".026454"),),
    "transmission_cost_recovery": (
        (_FIRST, ".022613", ".012673"), ("2025-03-01", ".015034", ".009490"),
        ("2025-09-01", ".021383", ".010825"), ("2026-03-20", ".017233", ".009319"),
        ("2026-09-29", ".017194", ".009298")),
    "energy_efficiency_cost_recovery": (
        (_FIRST, ".000990", ".000681"), ("2025-03-01", ".001072", ".000693"),
        ("2026-03-01", ".001101", ".000810")),
    "distribution_cost_recovery": (
        _ZERO, ("2025-01-30", ".001138", ".001786"), ("2025-08-04", ".002712", ".004234"),
        ("2026-03-20", ".004277", ".006536"), ("2026-09-29", ".003660", ".005594")),
    "transition_charge_3": (
        _ZERO, ("2026-01-30", "-.001801", "-.006599"), ("2026-04-30", "0", "0")),
    "system_restoration_charge": (
        (_FIRST, ".001170", ".001259"), ("2025-05-30", ".001126", ".001723"),
        ("2025-08-28", ".001402", ".001424"), ("2026-04-30", ".001667", ".001943"),
        ("2026-08-28", ".001217", ".001515")),
    "adfit_credit": (
        (_FIRST, "-.000059", "-.000063"), ("2025-08-28", "-.000072", "-.000071"),
        ("2026-08-28", "-.000070", "-.000083")),
    "regulatory_asset_recovery": (
        (_FIRST, ".000233", ".000171"), ("2025-07-22", "0", "0"),
        ("2026-07-30", "-.001329", "-.001857"), ("2026-08-28", "0", "0")),
    "mobile_temporary_emergency_facilities": (
        (_FIRST, ".00104", ".00088"), ("2025-09-01", ".00110", ".00084"),
        ("2026-09-01", ".00083", ".00063")),
    "rate_case_expense": ((_FIRST, ".0000852", ".0001420"), ("2025-09-22", "0", "0")),
}
_ITR = ((_FIRST, "-.008135"), ("2025-09-19", "0"), ("2026-07-30", "-.001362"), ("2026-08-28", "0"))


@dataclass(frozen=True)
class DeliveryRates:
    monthly: dict[str, Decimal]
    per_kwh: dict[str, Decimal]
    sources: tuple[str, ...]
    income_tax_refund_fraction: Decimal


def delivery_rates(schedule: str, first: date, last: date, *, bill_date: date, billing_month: date) -> DeliveryRates:
    """Price an original Central premises with a confirmed matching billing month and final-day AEP bill."""
    if schedule not in ("residential", "secondary_le_10_kw"):
        raise ValueError("Unverified AEP Texas Central delivery schedule.")
    sources = delivery_sources(first, last, bill_date=bill_date, billing_month=billing_month)
    end = bill_date.isoformat()
    column = 1 if schedule == "residential" else 2
    monthly = {"customer_charge": Decimal("1.27" if column == 1 else "1.45"),
               "metering_charge": Decimal("1.97" if column == 1 else "4.21")}
    per_kwh = {key: Decimal(next(row[column] for row in reversed(rows) if row[0] <= end))
               for key, rows in _RATES.items()}
    ndc = (".000186" if column == 1 else ".000174") if billing_month.month == 6 else "0"
    per_kwh["nuclear_decommissioning"] = Decimal(ndc)
    return DeliveryRates(monthly, per_kwh, sources, income_tax_refund_fraction(bill_date))


def income_tax_refund_fraction(bill_date: date) -> Decimal:
    return Decimal(next(value for start, value in reversed(_ITR) if start <= bill_date.isoformat()))


def delivery_sources(first: date, last: date, *, bill_date: date, billing_month: date) -> tuple[str, ...]:
    """Validate an AEP cycle 31 delivery invoice and return the governing filings."""
    if (type(first) is not date or type(last) is not date or first.day != 1 or
            last != first.replace(day=monthrange(first.year, first.month)[1]) or
            type(bill_date) is not date or bill_date != last or
            type(billing_month) is not date or billing_month != first):
        raise ValueError("AEP Central needs a complete calendar cycle, confirmed cycle-31 billing month and final-day delivery invoice.")
    if not date(2025, 1, 1) <= first <= date(2026, 11, 1):
        raise ValueError("Dates outside verified AEP Texas Central delivery coverage.")
    if first == date(2026, 1, 1):
        raise ValueError("Unverified cycle-31 allocation of the first February TC-3 refund on January 30, 2026.")
    if first in (date(2026, 7, 1), date(2026, 8, 1)):
        raise ValueError("Unverified cycle-31 allocation of the one-billing-month RAR and ITR reconciliation.")
    end = bill_date.isoformat()
    books = ((_FIRST, _JAN25), ("2025-03-01", _MAR25), ("2025-09-01", _SEP25),
             ("2026-09-29", _SEP26), ("2026-11-06", _NOV26))
    book = next(url for start, url in reversed(books) if start <= end)
    sources = [book, _BASE, _CALENDAR.format(first.year), _RIDER_ORDER]
    restoration = (("2025-05-30", _SRC_MAY25), ("2025-08-28", _SRC_AUG25),
                   ("2026-04-30", _SRC_APR26), ("2026-08-28", _SRC_AUG26))
    if end >= restoration[0][0]:
        sources.append(next(url for start, url in reversed(restoration) if start <= end))
    if "2025-08-04" <= end < "2025-09-01":
        sources.append(_SEP25)  # Reproduces the August 4 DCRF sheet.
    if first.year == 2026:
        sources.extend((_TC3_CLOSE, _SEP26))  # Also reproduces the March EECRF and January TC-3 sheets.
    if end >= "2026-03-20":
        sources.append(_MAR26 if end < "2026-09-29" else _FINAL26)
    return tuple(dict.fromkeys(sources))
