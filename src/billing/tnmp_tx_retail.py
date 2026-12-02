"""NEC Co-op Energy TNMP supply by bill-issue date.

Only independently reconciled EFLs appear here. A bill outside the explicit
inclusive dates has no verified supply price. TNMP delivery is separate.
"""
_UPLOADS = "https://neccoopenergy.com/wp-content/uploads/"
_TERMS = {
    "nec_tnmp_res": _UPLOADS + "2024/08/NEC-Co-op-Energy-Residential-IOU-Variable-Product-TOS-ENG-rev-4-18-24-added-Lubbock74.pdf",
    "nec_tnmp_small": _UPLOADS + "2024/08/NEC-Co-op-Energy-COM-IOU-Variable-Product-TOS-ENG-SPN-rev-4-18-24-added-Lubbock.pdf",
}

# Inclusive bill-issue dates, REP dollars/kWh, original PDF path and digest.
_ISSUES = {
    "nec_tnmp_res": (
        ("2025-02-01", "2025-02-28", "0.0688", "2025/01/EFL-2-1-25-RESIDENTIAL-TNMP.pdf",
         "605c8d64113842e2a786fc628e50864e9b763837893398eda58604aa3ff569a2"),
        ("2025-03-01", "2025-03-31", "0.0853", "2025/02/EFL-3-1-25-RESIDENTIAL-TNMP.pdf",
         "d1687a784d1ac78ffac8df3e94c345dcdd26275aa63b92aa8ac18010991407de"),
        ("2025-04-01", "2025-04-30", "0.0923", "2025/03/EFL-4-1-25-RESIDENTIAL-TNMP.pdf",
         "9766214eacaae05bb1f4f41f0f1cf62b34c581b8acba967b2d672593dbe96df7"),
        ("2025-06-01", "2025-06-30", "0.1022", "2025/05/EFL-6-1-25-RESIDENTIAL-TNMP.pdf",
         "aff7a2acd63367705e087583034caf64e43d171b1672845abb85eec9f79f70d3"),
        ("2025-07-01", "2025-07-31", "0.1032", "2025/06/EFL-7-1-25-RESIDENTIAL-TNMP.pdf",
         "bbf92a1a84ee2311fc938e7343f8bbbfbf12af9460fab6e00dab3094df70fe5e"),
        ("2025-08-01", "2025-08-31", "0.102", "2025/07/EFL-8-1-25-RESIDENTIAL-TNMP.pdf",
         "504c5daf6e4a81ca312d33fb60648112d1e7ad7e16af0a961df2ea8d0c00d5d4"),
        ("2025-10-01", "2025-10-02", "0.0841", "2025/10/EFL-10-1-25-RESIDENTIAL-TNMP.pdf",
         "fd595619bf972964fd8a45104c5418a6988ddf1f42d9bcbf75bdeac4e46739cc"),
        ("2025-10-03", "2025-10-31", "0.0781", "2025/10/EFL-10-3-25-RESIDENTIAL-TNMP.pdf",
         "45462475c9cee433e9ec0db87ab44ed62910ce4549814379a3a250058db15335"),
        ("2025-11-01", "2025-11-30", "0.0741", "2025/10/EFL-11-1-25-RESIDENTIAL-TNMP.pdf",
         "dd2202781459f512862c2defb34df0052b72a811d037e0642bb600b9e2ef6f38"),
        ("2025-12-01", "2025-12-31", "0.0691", "2025/12/EFL-12-1-25-RESIDENTIAL-TNMP.pdf",
         "465f030b616fda05d5fe2b33d8adf3768de1f24b596bc4a07dd2bbc7ee2ab952"),
        ("2026-01-01", "2026-01-31", "0.0781", "2025/12/EFL-1-1-26-RESIDENTIAL-TNMP.pdf",
         "4f5441a029d093ed895648d84c2601691ef8befa515eda2fd1f3f8662b36b359"),
        ("2026-02-01", "2026-02-28", "0.0799", "2026/01/EFL-2-1-26-RESIDENTIAL-TNMP.pdf",
         "cfa848c0052a6f7153ef2b9eec2cd6a76bd75faddaf58966aecf045592313a54"),
        ("2026-03-01", "2026-03-31", "0.0869", "2026/02/EFL-3-1-26-RESIDENTIAL-TNMP.pdf",
         "87b424dfb46247130afb2c79ae50a767a6e2680a2a33edd225b2a3a8104d3379"),
        ("2026-05-01", "2026-05-31", "0.0944", "2026/04/EFL-5-1-26-RESIDENTIAL-TNMP.pdf",
         "b90888b461e88a6c0e90e0aae66bad45b79621988344043dd148a68cd43646ca"),
        ("2026-06-01", "2026-06-30", "0.0974", "2026/05/EFL-6-1-26-RESIDENTIAL-TNMP.pdf",
         "7fb1739982e0e06c1cfe910b5057209a2db8082bfa114e063c099a479674c3c3"),
        ("2026-07-01", "2026-07-31", "0.0994", "2026/06/EFL-7-1-26-RESIDENTIAL-TNMP.pdf",
         "d54bbb6d96afb2ed3ea8c7925916c211079faa81ef53cb6deaba351f9db099be"),
        ("2026-08-01", "2026-08-31", "0.1008", "2026/07/EFL-8-1-26-RESIDENTIAL-TNMP.pdf",
         "2e3061857600b4fbd2ba1074184d4e7f67e75feaf4f698c67ae534f4056f40f4"),
        ("2026-09-01", "2026-09-30", "0.0944", "2026/08/EFL-9-1-26-RESIDENTIAL-TNMP.pdf",
         "af18e0bf7a1b6c83a632bfcca14275f423c3b22e1a2cd1aa17f38d0c314ba246"),
        ("2026-10-01", "2026-10-31", "0.0878", "2026/09/EFL-10-1-26-RESIDENTIAL-TNMP.pdf",
         "acbd6d432f0759bbbc8a38ba3c2c903c756dfc263d030bff2ce12e08be489e1e"),
        ("2026-11-01", "2026-11-30", "0.0778", "2026/10/EFL-11-1-26-RESIDENTIAL-TNMP.pdf",
         "d2af67e2e22691c5fb60eccc4ac9681d56cef492306f36d6296d9bcf6f08953f"),
    ),
    "nec_tnmp_small": (
        ("2025-02-01", "2025-02-28", "0.0688", "2025/01/EFL-2-1-25-SM-COMM-TNMP.pdf",
         "86bdbc527aa447914c3cb405d19c166bfc87f34d00933179ad4a9e7a269435b4"),
        ("2025-03-01", "2025-03-31", "0.0853", "2025/02/EFL-3-1-25-SM-COMM-TNMP.pdf",
         "e53ab82a8b7198ac2fa6cf60291760b973010492bd1a6aad5f33722976718da9"),
        ("2025-04-01", "2025-04-30", "0.0923", "2025/03/EFL-4-1-25-SM-COMM-TNMP.pdf",
         "4d234dcfe3269dc7c6fb00d229204d2995d0c400f0b82f59efcd551b920944b9"),
        ("2025-07-01", "2025-07-31", "0.1032", "2025/06/EFL-7-1-25-SM-COMM-TNMP.pdf",
         "f059418874c328af05aa1cbc34a608bd18f9ab6d1fe46a9365c925f076433fa2"),
        ("2025-10-01", "2025-10-02", "0.0841", "2025/10/EFL-10-1-25-SM-COMM-TNMP.pdf",
         "f73da6fe50670963e55065ba6b8d3a784700912538c81a32792a53a7eee0562f"),
        ("2025-11-01", "2025-11-30", "0.0741", "2025/10/EFL-11-1-25-SM-COMM-TNMP.pdf",
         "8402ebb1a3ce6baf4ded20408106a533a141524b35957d23da405bdb54113ffb"),
        ("2025-12-01", "2025-12-31", "0.0691", "2025/12/EFL-12-1-25-SM-COMM-TNMP.pdf",
         "6ef0f56ee08bfb64f7670425abee6ae6837c14efef25b6487b9af4681791e014"),
        ("2026-01-01", "2026-01-31", "0.0781", "2025/12/EFL-1-1-26-SM-COMM-TNMP.pdf",
         "8af41f2740228a93be8cf1fe03b8be4db8db72d23dbd508aac8294e153954b09"),
        ("2026-02-01", "2026-02-28", "0.0799", "2026/01/EFL-2-1-26-SM-COMM-TNMP.pdf",
         "54c5fe4b4925b7dd86c77ec96cc58913534f63a68097481f14ffdf708f3d73dd"),
        ("2026-03-01", "2026-03-31", "0.0869", "2026/02/EFL-3-1-26-SM-COMM-TNMP.pdf",
         "3f78b397a94e5fe027e0eff6cd1bfdef07f864e7cfe82eb223ff631e6afc27d5"),
        ("2026-04-01", "2026-04-30", "0.0877", "2026/03/EFL-4-1-26-SM-COMM-TNMP.pdf",
         "bfb81949b9f49cec00ba9ef7ddc8c78cf6f2483623056481dbc95ecb79cd3085"),
        ("2026-05-01", "2026-05-31", "0.0944", "2026/04/EFL-5-1-26-SM-COMM-TNMP.pdf",
         "801925a495c0a025ecd6768744fdd9c0288363a3a0c9be6ad44d8ba9fa1c89eb"),
        ("2026-06-01", "2026-06-30", "0.0974", "2026/05/EFL-6-1-26-SM-COMM-TNMP.pdf",
         "8ad4e23295bc909e38ae51b32514cbf2e5c42c785d5a5b80f3cfa44f5a8d4e1f"),
        ("2026-07-01", "2026-07-31", "0.0994", "2026/06/EFL-7-1-26-SM-COMM-TNMP.pdf",
         "589d67113238b8d44489d538ea83977adecef2a7994d9e0338798fecf6313e80"),
        ("2026-08-01", "2026-08-31", "0.1008", "2026/07/EFL-8-1-26-SM-COMM-TNMP.pdf",
         "576fa12b426e558e8410c064680ac786ee5336840ca3c76f4514cdcc79abd88b"),
        ("2026-09-01", "2026-09-30", "0.0944", "2026/08/EFL-9-1-26-SM-COMM-TNMP.pdf",
         "77407ae47a7c2d47786d7a4b37af596b79b924636ba888ea7c4a85e834c8e345"),
    ),
}


def _offer(plan, issue, end, price, pdf, digest):
    residential = plan == "nec_tnmp_res"
    return {
        "product": "NEC Co-op Energy residential variable" if residential else "NEC Co-op Energy small-commercial variable",
        "supplier": "NEC Co-op Energy",
        "schedule": "residential" if residential else "secondary_le_5_kw",
        "label_date": issue,
        "bill_end": end,
        "term_months": 0,
        "monthly": "7.50",
        "per_kwh": price,
        "source": _UPLOADS + pdf,
        "terms": _TERMS[plan],
        "sha256": digest,
        "enrollment_confirmation": (
            "Active NEC residential IOU variable membership and a non-demand meter"
            if residential else
            "Active NEC commercial IOU variable membership on single-phase secondary service "
            "with peak demand strictly below 10 kW"
        ),
    }


VARIABLE_OFFERS = {
    plan: {issue: _offer(plan, issue, end, price, pdf, digest)
           for issue, end, price, pdf, digest in records}
    for plan, records in _ISSUES.items()
}
