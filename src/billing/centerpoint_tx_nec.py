"""NEC Co-op Energy CenterPoint Houston supply by bill-issue date.

Only independently reconciled EFLs appear here. A bill outside the explicit
inclusive dates has no verified supply price. Houston delivery is separate.
"""
_UPLOADS = "https://neccoopenergy.com/wp-content/uploads/"
_TERMS = {
    "nec_houston_res": _UPLOADS + "2024/08/NEC-Co-op-Energy-Residential-IOU-Variable-Product-TOS-ENG-rev-4-18-24-added-Lubbock74.pdf",
    "nec_houston_small": _UPLOADS + "2024/08/NEC-Co-op-Energy-COM-IOU-Variable-Product-TOS-ENG-SPN-rev-4-18-24-added-Lubbock.pdf",
}

# Inclusive bill-issue dates, REP dollars/kWh, original PDF path and digest.
_ISSUES = {
    "nec_houston_res": (
        ("2025-02-01", "2025-02-28", "0.0688", "2025/01/EFL-2-1-25-RESIDENTIAL-Centerpoint.pdf",
         "c7e826b9a742414c4786fb91de999dbcbafa3090be3bf02ba9ecb73077f425ee"),
        ("2025-03-01", "2025-03-31", "0.0853", "2025/02/EFL-3-1-25-RESIDENTIAL-Centerpoint.pdf",
         "567dd46f27cd72793177cb60b2a7d3ce622d9aaafca1b7f6feda825a7fb97ea9"),
        ("2025-04-01", "2025-04-30", "0.0923", "2025/03/EFL-4-1-25-RESIDENTIAL-Centerpoint.pdf",
         "db7258a51da8bfe9f2b250acd1923ab9ef9768f7b38d0bc287e91ec75c8f84e2"),
        ("2025-05-01", "2025-05-31", "0.0963", "2025/04/EFL-5-1-25-RESIDENTIAL-Centerpoint.pdf",
         "4ea564e6485f6b159043693c67a3982def85fc842be46320e4d91ae35aa48881"),
        ("2025-06-01", "2025-06-30", "0.1022", "2025/05/EFL-6-1-25-RESIDENTIAL-Centerpoint.pdf",
         "858ef8ad17a778702286543b51ae27e11f8fab13797f600a17fd2378c7ddbba6"),
        ("2025-07-01", "2025-07-31", "0.1032", "2025/06/EFL-7-1-25-RESIDENTIAL-Centerpoint.pdf",
         "cac1d9424bc26ef1ddbf29f1bc1c83740adb6248dbc21c9da2c952bd74771aa0"),
        ("2025-08-01", "2025-08-31", "0.102", "2025/07/EFL-8-1-25-RESIDENTIAL-Centerpoint.pdf",
         "28f2d2c65f788e31d5b7e115bf65d6eceaa1d8b86f0771acab3b53fd0919de0a"),
        ("2025-09-01", "2025-09-30", "0.0983", "2025/08/EFL-9-1-25-RESIDENTIAL-Centerpoint.pdf",
         "4a322b0db1adcce9ca36555d90a3fed218a1a11a2a5e4935bc02303aa2157694"),
        ("2025-11-01", "2025-11-30", "0.0741", "2025/10/EFL-11-1-25-RESIDENTIAL-Centerpoint.pdf",
         "66e50bea332ea145cb133dceea9caccb3fae4cd976f62a0895e49213199038e9"),
        ("2026-01-01", "2026-01-31", "0.0781", "2025/12/EFL-1-1-26-RESIDENTIAL-Centerpoint.pdf",
         "6fe80307540694ea1369bdf004e4bd60aa9ce1137179b2ef50c221edcd237b56"),
        ("2026-03-01", "2026-03-31", "0.0869", "2026/02/EFL-3-1-26-RESIDENTIAL-Centerpoint.pdf",
         "99c9f649a5a7918b188edc00342c7f5406884a7738b1a8bff1c5fb943d728887"),
        ("2026-04-01", "2026-04-30", "0.0877", "2026/03/EFL-4-1-26-RESIDENTIAL-Centerpoint.pdf",
         "63a139a4d571d8b45976f48163c75eb64bc6ef7f6b31b9af88b3b6d5b7059b95"),
        ("2026-05-01", "2026-05-31", "0.0944", "2026/04/EFL-5-1-26-RESIDENTIAL-Centerpoint.pdf",
         "e8f41ad72ff6940efbf060608ae8de6eed9e74d9fd0d7288b4cedf98dd680c58"),
        ("2026-06-01", "2026-06-30", "0.0974", "2026/05/EFL-6-1-26-RESIDENTIAL-Centerpoint.pdf",
         "3ce0a4666abc9a787f0aabfc1041758125db444b57e6f800ad37e71f5f51821c"),
        ("2026-07-01", "2026-07-31", "0.0994", "2026/06/EFL-7-1-26-RESIDENTIAL-Centerpoint.pdf",
         "1a054d1c86de4f1d24e44569a21fb4023f6609b4ef96c97c77c43930208946ed"),
        ("2026-10-01", "2026-10-31", "0.0878", "2026/09/EFL-10-1-26-RESIDENTIAL-Centerpoint.pdf",
         "5b367d91742e249f23c571caeac53b77c3a0c6d425d377ffd82503a4c5b5297d"),
    ),
    "nec_houston_small": (
        ("2025-02-01", "2025-02-28", "0.0688", "2025/01/EFL-2-1-25-SM-COMM-Centrpt.pdf",
         "e9d846898b71e846bbeed36bb11ab49f28cb209a1519b09a29743ac537ddea7d"),
        ("2025-03-01", "2025-03-31", "0.0853", "2025/02/EFL-3-1-25-SM-COMM-Centrpt.pdf",
         "f5f63c96405fc60ff23dfe98bf28ce2967dbc947dbdb58e67dae31806d59252c"),
        ("2025-04-01", "2025-04-30", "0.0923", "2025/03/EFL-4-1-25-SM-COMM-Centrpt.pdf",
         "db2518d4e4d349c78a25b6fe4ff7b98f9cce67e2138ff2706e7540b475ae375f"),
        ("2025-05-01", "2025-05-31", "0.0963", "2025/04/EFL-5-1-25-SM-COMM-Centrpt.pdf",
         "69d0455c85cfaededfe8904e30a94a7d98f629ce8e68540e87bdece9385a85f9"),
        ("2025-06-01", "2025-06-30", "0.1022", "2025/05/EFL-6-1-25-SM-COMM-Centrpt.pdf",
         "302ff5852c6d358543636aa9a845181130e4363a7243048f6e5bf0645b668330"),
        ("2025-07-01", "2025-07-31", "0.1032", "2025/06/EFL-7-1-25-SM-COMM-Centrpt.pdf",
         "4cdc91c7969d9dd4ffd52415ad5b2e5a6f24573e2d7c885d2305aebc1c56f6c5"),
        ("2025-08-01", "2025-08-31", "0.102", "2025/07/EFL-8-1-25-SM-COMM-Centrpt.pdf",
         "e9e2d2dbaae5dba2f8f64152f5251cba635818da182f5ac20f2d570c4a980c48"),
        ("2025-09-01", "2025-09-30", "0.0983", "2025/08/EFL-9-1-25-SM-COMM-Centrpt.pdf",
         "a7e445d6c0215f297fb94a68a2fe1f916923903030770fa070f070eba68ab7c7"),
        ("2025-10-01", "2025-10-02", "0.0841", "2025/10/EFL-10-1-25-SM-COMM-Centrpt.pdf",
         "3eef102dd717f9ab9afb004ea03b088f706e83a1cc24d950853f16d787dd9bc9"),
        ("2025-10-03", "2025-10-31", "0.0781", "2025/10/EFL-10-3-25-SM-COMM-Centrpt.pdf",
         "5f43fa78d010a618fa0ba736a1d5063cbd39e108a7cd7ac9c40fc2a138a142da"),
        ("2025-11-01", "2025-11-30", "0.0741", "2025/10/EFL-11-1-25-SM-COMM-Centrpt.pdf",
         "f7fc2c8d194871a9c46fd08d7672b08ce6234268aacc84707a47b725d55e4391"),
        ("2025-12-01", "2025-12-31", "0.0691", "2025/12/EFL-12-1-25-SM-COMM-Centrpt.pdf",
         "060ad4d141b4726b7e2066c09f97379f3ef7fd3784e5a0f4b7b8b433039a7e64"),
        ("2026-01-01", "2026-01-31", "0.0781", "2025/12/EFL-1-1-26-SM-COMM-Centrpt.pdf",
         "d3dd79c3222455d3cf5987126951619a7a67e6e27aa34380b44e8de16460b831"),
        ("2026-03-01", "2026-03-31", "0.0869", "2026/02/EFL-3-1-26-SM-COMM-Centrpt.pdf",
         "8c704ba751862660c5baaf9b8aa81f7d92c59964677b58768cb67e0b7f74ea88"),
        ("2026-05-01", "2026-05-31", "0.0944", "2026/04/EFL-5-1-26-SM-COMM-Centrpt.pdf",
         "e5f4dd55b73c1fb934fafe2374dbb8f2f6cf2e663f03a4b5782ef7ea1241ecab"),
        ("2026-06-01", "2026-06-30", "0.0974", "2026/05/EFL-6-1-26-SM-COMM-Centrpt.pdf",
         "b7ac966faded7065857def94b2aec42a2477920b079bb102e52b7b2bf9bca2bb"),
        ("2026-07-01", "2026-07-31", "0.0994", "2026/06/EFL-7-1-26-SM-COMM-Centrpt.pdf",
         "e803d2dd19506959a52ce0ae5f55f07018e9a62233330ab6686ae08bc7cf6e14"),
        ("2026-08-01", "2026-08-31", "0.1008", "2026/07/EFL-8-1-26-SM-COMM-Centrpt.pdf",
         "f26aa22073f92930c78b0b8499ceebb5f849277236c7f92e84ba82273686c839"),
    ),
}


def _offer(plan, issue, end, price, pdf, digest):
    residential = plan == "nec_houston_res"
    return {
        "product": "NEC Co-op Energy residential variable" if residential else "NEC Co-op Energy small-commercial variable",
        "supplier": "NEC Co-op Energy",
        "schedule": "residential" if residential else "secondary_le_10_kva",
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
