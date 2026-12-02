"""Signed Texas REP offers issued specifically for the CenterPoint Houston territory.

These are supply prices. The dated CenterPoint delivery tariff is calculated
separately. See docs/CenterPoint_Houston_Retail.md for independent EFL checks.
"""

_FOURCHANGE = "https://www.4changeenergy.com/docs/"
_AMBIT = "https://mediaserver.ambitenergy.com/Media/Get/"


def _one_rate(version, issued, energy, sha256):
    return {
        "product": "4Change Energy One Rate 24",
        "supplier": "Value Based Brands LLC dba 4Change Energy",
        "schedule": "residential",
        "version": version,
        "label_date": issued,
        "term_months": 24,
        "monthly": "4.95",
        "per_kwh": energy,
        "source": _FOURCHANGE + "efl_" + version + ".pdf",
        "terms": _FOURCHANGE + "TOSA_4ChangeEnergy.pdf",
        "sha256": sha256,
        "positive_usage_required": True,
        "enrollment_confirmation": (
            "Signed 4Change CenterPoint residential offer, active paperless service with valid email, "
            "standard 9% renewable selection, ordinary monthly billing with no optional products, "
            "special charges, payment fees or contract amendments"
        ),
        "puca_treatment": "unverified",
    }


def _ambit_tsc(months, energy, document, sha256):
    return {
        "product": f"Ambit TSC {months}-month fixed",
        "supplier": "Ambit Texas, LLC",
        "schedule": "secondary_le_10_kva",
        "version": document + "250510",
        "label_date": "2025-05-10",
        "term_months": months,
        "monthly": "0.00",
        "per_kwh": energy,
        "usage_fee_below_kwh": 1250,
        "usage_fee_usd": "9.99",
        "source": _AMBIT + document + "/EN",
        "terms": _AMBIT + "TSCTermsOfService/en",
        "sha256": sha256,
        "enrollment_confirmation": (
            "Signed Ambit CenterPoint small-commercial contract for a single non-aggregated premise, "
            "monthly peak below 50 kW in the preceding 12 months, ordinary non-averaged billing, "
            "and no separate adjustments, optional services or one-time fees"
        ),
        "puca_treatment": "unverified",
    }


FIXED_OFFERS = {
    "fourchange_onerta24lah_c": _one_rate(
        "onerta24lah_c", "2024-08-15", "0.107319",
        "a6089a07a3159d3c83b3e0a184dfd5169259edc94d8271ca8ba283987a1d91ad",
    ),
    "fourchange_onerta24maa_c": _one_rate(
        "onerta24maa_c", "2025-03-01", "0.111203",
        "157bbd8984e90539bba3c273832492158dc6c584bcc3dcacda032d7ab75b11ad",
    ),
    "ambit_tsc12_20250510_cnp": _ambit_tsc(
        12, "0.1290", "TSC1YTCNG12_555_284_1",
        "0c8103beacb68d5db1a4a60880e8619f44570601d1a5169ffdfad2f3a2d850fc",
    ),
    "ambit_tsc24_20250510_cnp": _ambit_tsc(
        24, "0.1150", "TSC24MTCNG24_557_284_1",
        "6c60ccf01b979607baa37df21eb284a7357267202b69adbadd21eb00e7faaa2a",
    ),
}
