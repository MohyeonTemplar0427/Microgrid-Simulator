"""Dated CoServ base tariffs and monthly billing adjustments, in USD and delivered kWh."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

VERIFIED_THROUGH = date(2026, 12, 2)

_SITE = "https://www.coserv.com/"
_RES = _SITE + "service/residential/residential-rates/"
_COM = _SITE + "service/commercial/commercial-rates/"
_ARCHIVE = "https://web.archive.org/web/"
NOTICE_2025 = _SITE + "2025notice/"
NOTICE_2026 = _SITE + "about/tariffs-and-filings/2026-electric-notice/"
JAN_2026_SCRF = _ARCHIVE + "20260514015355if_/" + _SITE + "what-to-expect-on-your-january-bill-3/"

# §203.1 applies the uniform PCRF to both schedules. §203.2 supplies the common SCRF.
# Each entry identifies the billing month(s) explicitly covered by its dated primary source.
_FEB25 = _ARCHIVE + "20250214110922id_/" + _RES
_MAR25 = _ARCHIVE + "20250418195702if_/" + _SITE + "what-to-expect-on-your-march-bill-2/"
_APR25 = _ARCHIVE + "20250418191231/" + _SITE + "what-to-expect-on-your-april-bill-2/"
_MAY25 = _ARCHIVE + "20250520123413if_/" + _SITE + "help/how-is-dg-with-buyback-bill-calculated/"
_JUL25 = _ARCHIVE + "20250717031048/" + _COM
_SEP25 = _ARCHIVE + "20250905123742id_/" + _RES
_NOV25 = _ARCHIVE + "20251118034321/" + _RES
_DEC25 = _ARCHIVE + "20260104014936/" + _COM
_MAR26 = _ARCHIVE + "20260306022814/" + _COM
_MAY26 = _ARCHIVE + "20260514030013if_/" + _SITE + "es/servicio/residencial/tarifas-residenciales/"
_JUL26 = _ARCHIVE + "20260712085218/" + _COM
_AUG26 = _ARCHIVE + "20260813214752if_/" + _SITE + "es/servicio/comercial/tarifas-comerciales/"
_SEP26 = _SITE + "what-to-expect-on-your-september-bill/"

# Monthly PCRF in dollars per delivered kWh and the publication for that month.
_PCRF = {
    "2025-01": ("-0.010", _FEB25), "2025-02": ("-0.010", _FEB25),
    "2025-03": ("-0.010", _MAR25), "2025-04": ("-0.005", _APR25),
    "2025-05": ("-0.005", _MAY25), "2025-06": ("-0.005", _JUL25),
    "2025-07": ("-0.008", _JUL25), "2025-08": ("-0.010", _SEP25),
    "2025-09": ("-0.010", _SEP25), "2025-10": ("-0.010", _NOV25),
    "2025-11": ("-0.015", _NOV25), "2025-12": ("-0.015", _DEC25),
    "2026-01": ("-0.015", JAN_2026_SCRF), "2026-02": ("-0.015", _MAR26),
    "2026-03": ("-0.015", _MAR26), "2026-04": ("-0.008", _MAY26),
    "2026-05": ("-0.006", _MAY26), "2026-06": ("-0.006", _JUL26),
    "2026-07": ("-0.005", _JUL26), "2026-08": ("-0.005", _AUG26),
    "2026-09": ("-0.010", _SEP26), "2026-10": ("-0.013", _COM),
    "2026-11": ("-0.013", _COM),
}
MONTHS = tuple(_PCRF)
_SCRF = {"2025": Decimal("0.0049"), "2026": Decimal("0.0045")}


@dataclass(frozen=True)
class CoServRates:
    customer: Decimal
    energy: Decimal
    pcrf: Decimal
    scrf: Decimal
    sources: tuple[str, ...]


def base_for_month(month: str, plan: str) -> tuple[Decimal, Decimal, tuple[str, ...]]:
    """Monthly customer and per-kWh base charges effective for service in this month."""
    if plan not in ("RES", "COM"):
        raise ValueError("Select CoServ Standard Residential or Commercial below 35 kW.")
    if month not in (*MONTHS, "2026-12"):
        raise ValueError("Select a verified CoServ base tariff month in YYYY-MM format.")
    if month < "2025-11":
        customer, energy = ("10", "0.127400") if plan == "RES" else ("25", "0.136943")
        return Decimal(customer), Decimal(energy), (NOTICE_2025,)
    customer, energy = ("15", "0.123281") if plan == "RES" else ("30", "0.133524")
    if month == "2026-12":
        return Decimal("20" if plan == "RES" else "40"), Decimal(energy), (NOTICE_2025, NOTICE_2026)
    return Decimal(customer), Decimal(energy), (NOTICE_2025,)


def rates_for_month(month: str, plan: str) -> CoServRates:
    """Return the rates when service and adjustment billing month coincide.

    Call base_for_month separately when service has a different effective base.
    """
    customer, energy, sources = base_for_month(month, plan)
    if month not in MONTHS:
        raise ValueError("No verified CoServ PCRF and SCRF pair for the selected billing month.")
    pcrf, source = _PCRF[month]
    scrf = _SCRF[month[:4]]
    return CoServRates(customer, energy, Decimal(pcrf), scrf, tuple(dict.fromkeys((*sources, source, JAN_2026_SCRF))))
