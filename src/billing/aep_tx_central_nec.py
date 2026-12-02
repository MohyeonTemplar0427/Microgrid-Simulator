"""NEC Co-op Energy AEP Texas Central supply by bill-issue date.

Only independently reconciled EFLs appear here. A bill outside the explicit
inclusive dates has no verified supply price. AEP delivery is separate.
"""
_UPLOADS = "https://neccoopenergy.com/wp-content/uploads/"
_TERMS = {
    "nec_aep_central_res": _UPLOADS + "2024/08/NEC-Co-op-Energy-Residential-IOU-Variable-Product-TOS-ENG-rev-4-18-24-added-Lubbock74.pdf",
    "nec_aep_central_small": _UPLOADS + "2024/08/NEC-Co-op-Energy-COM-IOU-Variable-Product-TOS-ENG-SPN-rev-4-18-24-added-Lubbock.pdf",
}

# Inclusive bill-issue dates, REP dollars/kWh, original PDF path and digest.
_ISSUES = {
    "nec_aep_central_res": (
        ("2025-02-01", "2025-02-28", "0.0688", "2025/01/EFL-2-1-25-RESIDENTIAL-AEP-TCC.pdf",
         "db6ec680e5720ca6c83c03a3b4d5e2f00d994edc1ab4f02b12394623bec5b4d2"),
        ("2025-03-01", "2025-03-31", "0.0853", "2025/02/EFL-3-1-25-RESIDENTIAL-AEP-TCC.pdf",
         "d869328223955aa6503c2cec1233b141586d0d1f79fe81a15249714f622b63ec"),
        ("2025-04-01", "2025-04-30", "0.0923", "2025/03/EFL-4-1-25-RESIDENTIAL-AEP-TCC.pdf",
         "83930cb74a55176ec4e9793c71dca5b9d21fbd16101862e69e3364d0442473e9"),
        ("2025-05-01", "2025-05-31", "0.0963", "2025/04/EFL-5-1-25-RESIDENTIAL-AEP-TCC.pdf",
         "ed4d418427c7b5b2ab9cf94da3658947f47e174d766210b5503f444af07bf783"),
        ("2025-06-01", "2025-06-30", "0.1022", "2025/05/EFL-6-1-25-RESIDENTIAL-AEP-TCC.pdf",
         "aba520fb6fd2a1725ef472199fa0ff650f1285df0cc8cd80c8a2a94a950fc735"),
        ("2025-07-01", "2025-07-31", "0.1032", "2025/06/EFL-7-1-25-RESIDENTIAL-AEP-TCC.pdf",
         "888ce2120c1258053682e6e0b6b90a73f0058f13c22224e0efff3b75b49c0617"),
        ("2025-08-01", "2025-08-31", "0.102", "2025/07/EFL-8-1-25-RESIDENTIAL-AEP-TCC.pdf",
         "c70d82ac680b940e84e5013d9f523e884945030048593291855b0083c553528a"),
        ("2025-09-01", "2025-09-30", "0.0983", "2025/08/EFL-9-1-25-RESIDENTIAL-AEP-TCC.pdf",
         "cc3352918b8f8a7e73c740327d43daedcd062717fd38b3a3c665c49804dbd187"),
        ("2025-10-01", "2025-10-02", "0.0841", "2025/10/EFL-10-1-25-RESIDENTIAL-AEP-TCC.pdf",
         "2075dc68b61f9e5403334bf023695099819f6a619b0fd1ad480946cda6514ec7"),
        ("2025-10-03", "2025-10-31", "0.0781", "2025/10/EFL-10-3-25-RESIDENTIAL-AEP-TCC.pdf",
         "27ca6856bbf5895413d8eb4b88204f79ad83f9848ab0dd05ae0d95a44bcaa5b2"),
        ("2025-11-01", "2025-11-30", "0.0741", "2025/10/EFL-11-1-25-RESIDENTIAL-AEP-TCC.pdf",
         "1c77a02fb37790bb4bb384669564f0134828f0379f3c0a58f1f7f7840cb23cbe"),
        ("2025-12-01", "2025-12-31", "0.0691", "2025/12/EFL-12-1-25-RESIDENTIAL-AEP-TCC.pdf",
         "2bb8c8d8fd040a76b5061de39e0a36b9f4396eb0892e1fd75431b4146a3f7fd2"),
        ("2026-01-01", "2026-01-31", "0.0781", "2025/12/EFL-1-1-26-RESIDENTIAL-AEP-TCC.pdf",
         "2aa17a9bc2460c08ecde1566f02c2baa72097d95c30e6ba862ce86a106581b12"),
        ("2026-02-01", "2026-02-28", "0.0799", "2026/01/EFL-2-1-26-RESIDENTIAL-AEP-TCC.pdf",
         "19ebf5985ff2193231683fc296bc7cf81623052dafe217b926b1d6913f34090e"),
        ("2026-03-01", "2026-03-31", "0.0869", "2026/02/EFL-3-1-26-RESIDENTIAL-AEP-TCC.pdf",
         "02520766fec5a1c0e3925874da12ce590c66fdfc6e2bf557dbf814dea94c6449"),
        ("2026-04-01", "2026-04-30", "0.0877", "2026/03/EFL-4-1-26-RESIDENTIAL-AEP-TCC.pdf",
         "606cb6043b056109ee51d673fac6f79813c500085c6c5dfece7fd6e4b0cdd187"),
        ("2026-05-01", "2026-05-31", "0.0944", "2026/04/EFL-5-1-26-RESIDENTIAL-AEP-TCC.pdf",
         "34de8bbb8f0f0d6bbddaa61ed1e64b2373c804084bceb4cb05bc89fb800dcfaa"),
        ("2026-06-01", "2026-06-30", "0.0974", "2026/05/EFL-6-1-26-RESIDENTIAL-AEP-TCC.pdf",
         "2bcfface68283e7f9f97931d04dfde8f82fea109265a5be3c9b1b34eb0622742"),
        ("2026-07-01", "2026-07-31", "0.0994", "2026/06/EFL-7-1-26-RESIDENTIAL-AEP-TCC.pdf",
         "c7ab31c4712330c24f72083b6384891a3af637a2841b989a57ad6e1ce69c0e16"),
        ("2026-08-01", "2026-08-31", "0.1008", "2026/07/EFL-8-1-26-RESIDENTIAL-AEP-TCC.pdf",
         "9a508c5e62c8d6e4fd88f768e9371eefd378a28291a19e639a7fdcd9f51f7e0d"),
        ("2026-09-01", "2026-09-30", "0.0944", "2026/08/EFL-9-1-26-RESIDENTIAL-AEP-TCC.pdf",
         "06b4085b6dc87ee9e52ba0b9ed892b4d92b5dd743c7c52df205328b50e6ad2f9"),
        ("2026-10-01", "2026-10-31", "0.0878", "2026/09/EFL-10-1-26-RESIDENTIAL-AEP-TCC.pdf",
         "1476df705644d1188da9a50b8b35688e52840318689575cd1af29d779789b6c3"),
        ("2026-11-01", "2026-11-30", "0.0778", "2026/10/EFL-11-1-26-RESIDENTIAL-AEP-TCC.pdf",
         "71c53aefcbcb3ec616a15a9bf4a99dbc2ee15b1e768d87dae97f47ad5bb1342d"),
    ),
    "nec_aep_central_small": (
        ("2025-02-01", "2025-02-28", "0.0688", "2025/01/EFL-2-1-25-SM-COMM-AEP-TCC.pdf",
         "28c135a30d4099652b9ef290fa8ef5ba6a810afba65c29298509085c30e373f1"),
        ("2025-03-01", "2025-03-31", "0.0853", "2025/02/EFL-3-1-25-SM-COMM-AEP-TCC.pdf",
         "0bfe64d08a3811b290b27b38379b02e6da67de1742bea97cb9567a8bbda116df"),
        ("2025-04-01", "2025-04-30", "0.0923", "2025/03/EFL-4-1-25-SM-COMM-AEP-TCC.pdf",
         "8d45455894a6ad24b574af198e4c37c15313c12cf5a90aff15ceda20f1cfd437"),
        ("2025-06-01", "2025-06-30", "0.1022", "2025/05/EFL-6-1-25-SM-COMM-AEP-TCC.pdf",
         "8e4a685dfb8d9450633f716b5e78734523fee52d92c26ea58db6642040e67ca4"),
        ("2025-07-01", "2025-07-31", "0.1032", "2025/06/EFL-7-1-25-SM-COMM-AEP-TCC.pdf",
         "546dadaae7f3bfb82d78c00b119abe5f32ed863e01fc784d3bd2eb1e9c847026"),
        ("2025-08-01", "2025-08-31", "0.102", "2025/07/EFL-8-1-25-SM-COMM-AEP-TCC.pdf",
         "8c89de6bb5854eabac65d07acc7d4e603aa1ab87a696fc38898fc91af9d1be71"),
        ("2025-09-01", "2025-09-30", "0.0983", "2025/08/EFL-9-1-25-SM-COMM-AEP-TCC.pdf",
         "f240fb11b3ada23ea070a748901543ae5fc6d5e1e62059b50fbe7c016ac1ac1c"),
        ("2026-01-01", "2026-01-31", "0.0781", "2025/12/EFL-1-1-26-SM-COMM-AEP-TCC.pdf",
         "2c00d894aec6a11db3e00af240a0d42ea96052d2062e664ca75dec4fefa3d5f1"),
        ("2026-02-01", "2026-02-28", "0.0799", "2026/01/EFL-2-1-26-SM-COMM-AEP-TCC.pdf",
         "3bfa8f2f8732cfcec4f01167fa6409509b93c6fddf61168fe3c3113034bb5acc"),
        ("2026-03-01", "2026-03-31", "0.0869", "2026/02/EFL-3-1-26-SM-COMM-AEP-TCC.pdf",
         "72f7529f4b5fba8454eee2ac2769373a682f43d800b5a1bd00549ef32971ec1b"),
        ("2026-04-01", "2026-04-30", "0.0877", "2026/03/EFL-4-1-26-SM-COMM-AEP-TCC.pdf",
         "0a0d4eb1b3fdaa0d6436623457a97e49cba61908dd31dcff6fd38b3154c51dfb"),
        ("2026-05-01", "2026-05-31", "0.0944", "2026/04/EFL-5-1-26-SM-COMM-AEP-TCC.pdf",
         "44b28a7df2d4f1fd5d254cba5f2a5c59fc7a834fef666df38e710f35c2046ab2"),
        ("2026-06-01", "2026-06-30", "0.0974", "2026/05/EFL-6-1-26-SM-COMM-AEP-TCC.pdf",
         "b84deedd1f23ccc83760b9c07cecbdb02b171cc9477ae3e25210d64c32692a37"),
        ("2026-07-01", "2026-07-31", "0.0994", "2026/06/EFL-7-1-26-SM-COMM-AEP-TCC.pdf",
         "206b26d4540c61812675171cf340020a70a08c98bc73d25c50b98631c3ab3258"),
        ("2026-08-01", "2026-08-31", "0.1008", "2026/07/EFL-8-1-26-SM-COMM-AEP-TCC.pdf",
         "509a77ec56f67d33905294e869e709447424889108de029407e09a45fcd44c83"),
        ("2026-09-01", "2026-09-30", "0.0944", "2026/08/EFL-9-1-26-SM-COMM-AEP-TCC.pdf",
         "8ced5463d1d802857a64f284bc8859fb786e0e0542916fa6f184acc7bc4f2521"),
        ("2026-10-01", "2026-10-31", "0.0878", "2026/09/EFL-10-1-26-SM-COMM-AEP-TCC.pdf",
         "952a3176afd82bc2b8916aced48746c5d5c29bca359d8f4cfaf7648b5bce1af5"),
        ("2026-11-01", "2026-11-30", "0.0778", "2026/10/EFL-11-1-26-SM-COMM-AEP-TCC.pdf",
         "9f98782eb6f5b01e907cbd4b5a916b89216f6aafba4f287ce6cc52c5a792bcbc"),
    ),
}


def _offer(plan, issue, end, price, pdf, digest):
    residential = plan == "nec_aep_central_res"
    return {
        "product": "NEC Co-op Energy residential variable" if residential else "NEC Co-op Energy small-commercial variable",
        "supplier": "NEC Co-op Energy",
        "schedule": "residential" if residential else "secondary_le_10_kw",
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
