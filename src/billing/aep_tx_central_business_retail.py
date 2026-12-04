"""May 2025 Ambit Texas Central demand-billed small-commercial EFLs."""
_MEDIA = "https://mediaserver.ambitenergy.com/Media/Get/"
_LABELS = (
    (
        12,
        "0.1290",
        "TSC1YTCNG12_555_288_1",
        "d1033e7f4e89ec9e546410d03bedba05053dcac96c20f9a2363ce1dc8158b82e",
    ),
    (
        24,
        "0.1150",
        "TSC24MTCNG24_557_288_1",
        "6ce3d93c83fb9a1e6f07b04e10255b1d88e4006853fbec78c7e09573a64ca8e8",
    ),
)
AMBIT_CENTRAL_OFFERS = {
    f"ambit_central_{term}_demand": dict(
        product=f"Ambit TSC {term}-month fixed",
        supplier="Ambit Texas, LLC",
        schedule="secondary_gt_10_kw",
        label_date="2025-05-10",
        source=_MEDIA + document + "/EN",
        terms=_MEDIA + "TSCTermsOfService/EN",
        sha256=digest,
        term_months=term,
        monthly="0.00",
        per_kwh=price,
        usage_fee_below_kwh=1250,
        usage_fee_usd="9.99",
    )
    for term, price, document, digest in _LABELS
}
