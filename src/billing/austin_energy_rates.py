"""Austin Energy standard inside-city rates, selected by rendered bill month."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


VERIFIED_THROUGH = date(2026, 12, 2)
_CITY_RECORD = "https://services.austintexas.gov/edims/document.cfm?id="
_UTILITY_PDFS = "https://austinenergy.com/-/media/"
FY25_TARIFF = _CITY_RECORD + "439046"
FY26_TARIFF = (
    _UTILITY_PDFS + "project/websites/shared/pdfs/rates/tariff.pdf"
    "?hash=26A06969DF3D4CDEFBB3D9DC24A277FA&rev=8da59e9d56ce47e5ac850bb88c436a4f"
)
FY27_TARIFF = (
    _UTILITY_PDFS + "Project/Websites/shared/PDFs/Rates/City-of-Austin-Electric-Tariff-FY-2026-2027.pdf"
    "?hash=1DF9D3205F908A387295135F6250417E&rev=6afa3fc80b9941e1beb3b7471e7fdf8f&sc_lang=en"
)
_JULY26 = (
    _UTILITY_PDFS + "project/websites/shared/pdfs/rates/coa-utilities-rates-and-fees.pdf"
    "?hash=9E63ABF3EEC93169838705FEC303ED29&rev=0d2ed0a98fd640bda2e9e05390fd9034"
)


@dataclass(frozen=True)
class InsideCityRates:
    customer: Decimal
    tier_rates: tuple[Decimal, ...]
    tier_limits: tuple[int, ...]
    psa: Decimal
    psa_adjustment: Decimal
    regulatory: Decimal
    service_area: Decimal
    customer_assistance: Decimal
    energy_efficiency: Decimal
    sources: tuple[str, ...]
    demand_per_kw: Decimal
    regulatory_per_kw: Decimal


@dataclass(frozen=True)
class _Tariff:
    url: str
    res_customer: str
    res_energy: tuple[str, ...]
    sv1_customer: str
    sv1_energy: str
    psa: str
    regulatory: str
    service_area: str
    res_assistance: str
    sv1_assistance: str
    energy_efficiency: str
    sv2_customer: str
    sv2_energy: str
    sv2_demand: str
    sv2_regulatory_per_kw: str


_FY25 = _Tariff(
    FY25_TARIFF, "15.00", ("0.04106", "0.05138", "0.07525", "0.10884"),
    "36.41", "0.02980", "0.05322", "0.01338", "0.00206", "0.00444", "0.00187", "0.00349",
    "57.22", "0.01840", "9.36", "3.73",
)
_FY26 = _Tariff(
    FY26_TARIFF, "16.50", ("0.04640", "0.05138", "0.07525", "0.10884"),
    "38.23", "0.03129", "0.04118", "0.01338", "0.00254", "0.00564", "0.00237", "0.00457",
    "60.08", "0.01932", "9.83", "3.73",
)
_FY27 = _Tariff(
    FY27_TARIFF, "17.35", ("0.04872", "0.05395", "0.07901", "0.11428"),
    "40.14", "0.03285", "0.03912", "0.01799", "0.00272", "0.00415", "0.00174", "0.00410",
    "63.08", "0.02029", "10.32", "5.03",
)

# Each FY25 entry cites the City's notice or fee sheet effective that month.
# The FY26 tariff requires notice of changes. Its December adjustment is
# corroborated by the July fee sheet and the succeeding Council redline.
_ADJUSTMENTS = {
    "2025-01": (_FY25, "-0.00987", ("443272",)),
    "2025-02": (_FY25, "-0.00987", ("444824",)),
    "2025-03": (_FY25, "-0.00987", ("446003",)),
    "2025-04": (_FY25, "-0.00987", ("447812",)),
    "2025-05": (_FY25, "-0.01204", ("450062", "450527")),
    "2025-06": (_FY25, "-0.01204", ("452042",)),
    "2025-07": (_FY25, "-0.01204", ("453441",)),
    "2025-08": (_FY25, "-0.01204", ("455841",)),
    "2025-09": (_FY25, "-0.01204", ("459656",)),
    "2025-10": (_FY25, "-0.01204", ("459345",)),
    "2025-11": (_FY26, "0.00000", ("461309", "462099")),
    "2025-12": (_FY26, "-0.00206", ("463097", "463329")),
}
for _month in range(1, 10):
    _ADJUSTMENTS[f"2026-{_month:02}"] = (_FY26, "-0.00206", ("463097", _JULY26, "478682"))
for _month in range(10, 13):
    _ADJUSTMENTS[f"2026-{_month:02}"] = (_FY27, "0.00000", ("482768",))

MONTHS = tuple(_ADJUSTMENTS)


def rates_for_month(month: str, plan: str) -> InsideCityRates:
    """Return monthly, energy and demand rates for a verified rendered bill month."""
    if plan not in ("RES", "SV1", "SV2"):
        raise ValueError("Select inside-city Austin Energy Residential, SV1 or SV2.")
    if not isinstance(month, str) or month not in _ADJUSTMENTS:
        raise ValueError("Select a verified Austin Energy rendered bill month in YYYY-MM format.")
    tariff, adjustment, records = _ADJUSTMENTS[month]
    residential = plan == "RES"
    customer, energy = {
        "RES": (tariff.res_customer, tariff.res_energy),
        "SV1": (tariff.sv1_customer, (tariff.sv1_energy,)),
        "SV2": (tariff.sv2_customer, (tariff.sv2_energy,)),
    }[plan]
    record_urls = tuple(
        record if record.startswith("https:") else _CITY_RECORD + record for record in records
    )
    return InsideCityRates(
        customer=Decimal(customer),
        tier_rates=tuple(map(Decimal, energy)),
        tier_limits=(300, 900, 2000) if residential else (),
        psa=Decimal(tariff.psa),
        psa_adjustment=Decimal(adjustment),
        regulatory=Decimal(tariff.regulatory) if plan != "SV2" else Decimal(0),
        service_area=Decimal(tariff.service_area),
        customer_assistance=Decimal(tariff.res_assistance if residential else tariff.sv1_assistance),
        energy_efficiency=Decimal(tariff.energy_efficiency),
        sources=(tariff.url, *record_urls),
        demand_per_kw=Decimal(tariff.sv2_demand) if plan == "SV2" else Decimal(0),
        regulatory_per_kw=Decimal(tariff.sv2_regulatory_per_kw) if plan == "SV2" else Decimal(0),
    )
