"""Ambit fixed commercial contracts for demand-billed TNMP secondary meters."""

TWELVE = "ambit_tnmp_12_demand"
TWENTY_FOUR = "ambit_tnmp_24_demand"

_MEDIA = "https://mediaserver.ambitenergy.com/Media/Get/"
_LABELS = (
    (TWELVE, 12, "0.1290", "TSC1YTCNG12_555_287_1",
     "cb2ee9975fe5cc29bd2e7c2b677ba22df17b261d1b30a3a01229c8832489b2fe"),
    (TWENTY_FOUR, 24, "0.1150", "TSC24MTCNG24_557_287_1",
     "4606dadd8013e4037ebc70df851bd2c1a16e1b6db2fae2789b8004448e63a698"),
)

AMBIT_TNMP_OFFERS = {
    key: {
        "supplier": "Ambit Texas, LLC",
        "product": f"Ambit TSC {months}-month fixed",
        "label_date": "2025-05-10",
        "source": _MEDIA + document + "/EN",
        "version": document + "250510",
        "sha256": digest,
        "terms": _MEDIA + "TSCTermsOfService/EN",
        "term_months": months,
        "monthly": "0.00",
        "per_kwh": price,
        "usage_fee_below_kwh": 1250,
        "usage_fee_usd": "9.99",
        "schedule": "secondary_gt_5_kw",
        "puca_treatment": "unverified",
    }
    for key, months, price, document, digest in _LABELS
}
