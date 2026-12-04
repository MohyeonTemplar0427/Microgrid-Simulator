"""PEC single-meter flat rates for complete local calendar service months."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


VERIFIED_THROUGH = date(2026, 12, 2)
MONTHS = tuple(f"2025-{m:02}" for m in range(1, 13)) + tuple(
    f"2026-{m:02}" for m in range(1, 12)
)

_BOARD = "https://pec.legistar1.com/pec/attachments/"
_POWER_2025 = _BOARD + "a7bc6738-715e-4c64-a4a7-6bd1747d45d8.pdf"
_SMALL_POWER_2025 = _BOARD + "d5ca579c-4285-4e49-836a-050139306cb2.pdf"
_DELIVERY_2025 = {
    "RFR": _BOARD + "d89e9c15-7bb2-435b-b112-7e42a0c1cbe5.pdf",
    "SP1": _SMALL_POWER_2025,
    "SP3": _SMALL_POWER_2025,
}
_RULES_2025 = _BOARD + "d55bc5b6-6621-4892-9f11-aa2ad80a0253.pdf"
_MARCH_2026 = _BOARD + "91c0ed3d-31e1-4170-a212-0211ac19993f.pdf"
_OCTOBER_2025_BILL = "https://mypec.com/wp-content/uploads/2023/11/PEC-FIXED-SAMPLE-BILL-2025-10.pdf"
_JULY_2026 = "https://web.archive.org/web/20260712144050id_/https://mypec.com/residential-rates/"
_OCTOBER_2026 = "https://mypec.com/wp-content/uploads/tariff/Tariff_and_Business_Rules.pdf"

# Keep PEC's June/October per-kWh transmission updates independent of its March rate revisions.
_TCOS_PERIODS = (
    ("2025-05", "0.023644", _RULES_2025),
    ("2025-09", "0.013909", _OCTOBER_2025_BILL),
    ("2026-05", "0.019930", _OCTOBER_2025_BILL),
    ("2026-09", "0.013900", _JULY_2026),
    ("2026-11", "0.020688", _OCTOBER_2026),
)


@dataclass(frozen=True)
class PecFlatRates:
    availability: Decimal
    delivery: Decimal
    base_power: Decimal
    tcos: Decimal
    paperless_credit: Decimal
    bank_draft_credit: Decimal
    sources: tuple[str, ...]


def rates_for_month(month: str, plan: str) -> PecFlatRates:
    """Return USD per meter-month and per delivered kWh; credits are positive magnitudes."""
    if plan not in ("RFR", "SP1", "SP3"):
        raise ValueError("Select PEC Residential, Farm and Ranch or single- or three-phase Small Power flat service.")
    if month not in MONTHS:
        raise ValueError("Select a verified complete PEC service month in YYYY-MM format.")

    residential = plan == "RFR"
    if month < "2025-03":
        availability, delivery = ("22.50", "0.028405") if residential else ("37.50", "0.021977")
        base_power = "0.058500"
    else:
        availability, delivery = {
            "RFR": ("32.50", "0.022546"), "SP1": ("37.50", "0.007849"), "SP3": ("57.50", "0.026506"),
        }[plan]
        base_power = "0.061900" if month < "2026-03" else "0.065900"

    _, tcos, transmission_source = next(period for period in _TCOS_PERIODS if month <= period[0])
    tariff_sources = (
        (_DELIVERY_2025[plan], _POWER_2025, _RULES_2025) if month < "2026-03" else (_MARCH_2026,)
    )
    if plan == "SP3" and month < "2025-03":
        # The predecessor Small Power schedule covered both phases before the March split.
        tariff_sources += (_BOARD + "1cc633bd-f5a4-4ca4-bb42-1b6509e0cdc9.pdf#page=8",)
    return PecFlatRates(
        availability=Decimal(availability),
        delivery=Decimal(delivery),
        base_power=Decimal(base_power),
        tcos=Decimal(tcos),
        paperless_credit=Decimal("1.00") if residential else Decimal("0"),
        bank_draft_credit=Decimal("1.50") if residential else Decimal("0"),
        sources=tuple(dict.fromkeys((*tariff_sources, transmission_source))),
    )
