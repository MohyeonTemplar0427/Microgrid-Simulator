"""CPS Energy's billed electric fuel and regulatory factors in dollars per kWh."""

from dataclasses import dataclass
from decimal import Decimal


_FINANCE = "https://www.cpsenergy.com/content/dam/corporate/en/Documents/Finance/"
_JAN26 = (
    "https://web.archive.org/web/20260105074921id_/"
    + _FINANCE
    + "20251222-FuelGasAdj-13mos-ADA-1226.pdf"
)
_DEC26 = _FINANCE + "RetailFueAdjustmentFactors_Dec2026_ada.pdf"
_DIGESTS = {
    _JAN26: "4c36ec661026747279c396db02d9c77f1ff8f3e1a15796dcebacc8eae9bfb2aa",
    _DEC26: "7d72e53fec1d50d83d3bd3e19c006ea0f1afbbb70b1982f10b5dd42d00e9c242",
}

# System fuel, combined residential, combined PL. Preserve the publisher's
# columns so each class's regulatory adjustment is their exact difference.
_FACTORS = {
    "2025-01": ("0.00698", "0.01991", "0.01710"),
    "2025-02": ("0.02412", "0.03838", "0.03488"),
    "2025-03": ("0.02153", "0.03579", "0.03229"),
    "2025-04": ("0.02695", "0.04121", "0.03771"),
    "2025-05": ("0.02526", "0.03952", "0.03602"),
    "2025-06": ("0.02240", "0.03666", "0.03316"),
    "2025-07": ("0.02752", "0.04178", "0.03828"),
    "2025-08": ("0.02064", "0.03490", "0.03140"),
    "2025-09": ("0.02086", "0.03512", "0.03162"),
    "2025-10": ("0.02782", "0.04208", "0.03858"),
    "2025-11": ("0.01752", "0.03438", "0.03009"),
    "2025-12": ("0.02773", "0.04459", "0.04030"),
    "2026-01": ("0.02127", "0.03813", "0.03384"),
    "2026-02": ("0.04265", "0.05841", "0.05478"),
    "2026-03": ("0.03232", "0.04808", "0.04445"),
    "2026-04": ("0.03077", "0.04653", "0.04290"),
    "2026-05": ("0.02301", "0.03877", "0.03514"),
    "2026-06": ("0.01587", "0.03163", "0.02800"),
    "2026-07": ("0.02401", "0.03977", "0.03614"),
    "2026-08": ("0.02527", "0.04103", "0.03740"),
    "2026-09": ("0.02569", "0.04145", "0.03782"),
    "2026-10": ("0.03023", "0.04599", "0.04236"),
    "2026-11": ("0.02731", "0.04307", "0.03944"),
}

MONTHS = tuple(_FACTORS)


@dataclass(frozen=True)
class MonthlyAdjustments:
    fuel: Decimal
    regulatory: Decimal
    sources: tuple[str, ...]
    source_sha256: tuple[str, ...]


def rates_for_month(month: str, schedule: str) -> MonthlyAdjustments:
    """Return the factors for a documented CPS billing month and retail class."""
    if schedule not in ("RE", "RES", "PL"):
        raise ValueError("Select the CPS Energy residential RE or commercial PL rate.")
    if not isinstance(month, str) or month not in _FACTORS:
        raise ValueError("Select a verified, completed CPS billing month in YYYY-MM format.")

    system_fuel, combined_res, combined_pl = _FACTORS[month]
    fuel = Decimal(system_fuel)
    combined = Decimal(combined_pl if schedule == "PL" else combined_res)
    source = _JAN26 if month < "2026-01" else _DEC26
    return MonthlyAdjustments(fuel, combined - fuel, (source,), (_DIGESTS[source],))
