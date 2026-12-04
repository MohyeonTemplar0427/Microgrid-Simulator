# AEP Texas Central and NEC Co-op Energy

The later commercial expansion adds Ambit demand-billed secondary contracts above 10 kW. [ERCOT commercial coverage](ERCOT_Commercial_Demand.md)

Select **AEP Texas · Central Division** in Electricity service. The residential choice pairs §6.1.1.1.1 with NEC's residential non-demand variable plan. The commercial choice pairs §6.1.1.1.2 with NEC's single-phase small-commercial variable plan. Both charge $7.50 per month for supply plus NEC's applicable price per imported kWh. The bill separately itemizes AEP's delivery charges and credits. Each result identifies Texas, ERCOT, the delivery utility, the retailer, the dated tariff sources and the retail Electricity Facts Label (EFL) hash. [AEP rate schedules](https://www.aeptexas.com/company/about/rates/) · [NEC retail chronology and price examples](AEP_Texas_Central_Retail.md)

## Account and dates

The initial scope covers established private premises on ordinary single-phase 120/240 V service with one delivery point and one meter. The customer must confirm the AEP Central rider territories that apply to that meter. Premises transferred from Oncor in McAllen or Mission have different rider treatment. The study returns a **recurring pretax subtotal**, excluding state and local taxes, municipal gross-receipts reimbursement and separately billed assessments. The hypothetical reference site for weather is Corpus Christi. [Account eligibility](AEP_Texas_Central_Eligibility.md)

Use complete calendar cycles for meters with a documented AEP **cycle 31** assignment, a normal full monthly charge, and an AEP delivery invoice rendered on the closing read date. AEP's published cycle 31 dates fall on the last day of each assigned billing month. The June billing month determines the nuclear decommissioning charge. Enter the actual NEC bill date independently for each cycle. The supported scope accepts regular NEC bills issued from the closing read through the following 31 days, subject to a reconciled EFL. [2025 AEP meter schedule](https://www.aeptexas.com/lib/docs/company/about/choice/TexasMeterReadingSchedule2025.xls) · [2026 schedule](https://www.aeptexas.com/lib/docs/company/about/choice/TexasMeterReadingSchedule2026.xls)

For a commercial account, enter its actual AEP class assignment, the current monthly peak in **kW** and the maximum over the preceding eleven monthly peaks. AEP's small-secondary schedule allows exactly 10 kW and imposes at least twelve months on the higher schedule after an exceedance. NEC independently requires current demand **below 10 kW**. A prior peak of exactly 10 kW can satisfy the AEP history limit. A current peak of exactly 10 kW fails the combined plan. The simulator checks measured account evidence and modeled 15-minute native load separately. Reducing imports with solar cannot establish eligibility. [Tariff and retail eligibility evidence](AEP_Texas_Central_Eligibility.md)

## Solar and storage

Supported configurations are grid only, non-export PV, and non-export PV with storage charged only by solar. For PV or storage, the account needs an effective AEP interconnection agreement and permission to operate for the exact installation, plus NEC and delivery-rider evidence that ordinary charges apply to metered imports. Export buyback, self-generation or standby charges, aggregation, special accounts and bill credits require separate terms. [AEP interconnection](https://www.aeptexas.com/business/builders/generating-equipment) · [NEC generation buyback](https://neccoopenergy.com/for-members/buyback/)

## Verified dates

The delivery ledger covers **20 of 23** completed months from January 2025 through November 2026. This includes all of 2025, February–June 2026 and September–November 2026. January 2026 remains blocked because the first February TC-3 refund began on January 30 and the evidence does not settle its cycle-31 allocation. July and August 2026 remain blocked because the RAR and ITR reconciliation was specified for one billing month across two month-end rate changes. [Filed delivery chronology](AEP_Texas_Central_Delivery.md)

| NEC plan | Verified retail **bill dates** | Eligible service months with same-day retail bills | Service months with at least one eligible regular retail bill date |
| --- | --- | ---: | ---: |
| Residential | February 2025–November 2026, including the separate October 3, 2025 price | 19 | 20 |
| Small commercial | February–April and June–September 2025, then January–November 2026 | 15 | 18 |

For example, residential January 2025 service can use the February 1 NEC label when that is the documented bill date. A January 31 retail bill has no verified label. For small commercial, October and November 2025 service have no eligible retail bill date within the supported 31-day window. This prevents a continuous 2025 commercial study. The browser checks delivery service dates and retail bill dates separately. [NEC issue dates, original labels and discrepancies](AEP_Texas_Central_Retail.md)

## Validation on December 2, 2026

The frozen engine was `d97123afc285a6a5f8b3ca7dc746dd67a5699fc72af2c43721d808ccd105d831` and the frontend fingerprint was `3ec424a097edfb235788cbf6406b8122f685e79210875b6abda4bdd7f8393a51`. The [candidate record](../.cache/aep_tx_central/pin.json) includes separate test and tool fingerprints. Local receipts and original source PDFs are in the ignored evidence directory.

All **304 selected tests** passed across two focused runs. The first run passed 303 checks and exposed an existing supplier-rejection test that expected the word “contract.” The backend correctly rejected the supplier. The corrected assertion passed in isolation on the same engine and frontend. Coverage included both AEP tariffs, Texas utility regressions, dispatch, DST, missing inputs, unsupported accounts and exports, the queued worker, saved settings and downloaded CSV/ZIP contents. JavaScript syntax passed. The full release suite, desktop GUI and other utilities’ historical matrices were outside this validation scope. [Initial focused report](../.cache/aep_tx_central/frozen_focused/report.json) · [Corrected supplier assertion](../.cache/aep_tx_central/supplier_guard/report.json)

The six studies below used a hypothetical eligible Corpus Christi account and historical weather. The 2025 residential study used an NEC invoice one day after each month-end read. The monthly studies used NEC invoices dated on the closing day. Amounts are verified recurring pretax charges in dollars.

| Service period | Account | Grid only | PV only | PV and battery |
| --- | --- | ---: | ---: | ---: |
| Full-year 2025 | Residential | 2,132.62 | 1,712.63 | 1,704.03 |
| June 2025 | Small commercial | 245.87 | 210.19 | 210.19 |
| May 2026 | Residential | 191.34 | 154.51 | 154.24 |
| May 2026 | Small commercial | 244.25 | 210.15 | 210.15 |
| October 2026 | Residential | 181.49 | 148.15 | 147.72 |
| October 2026 | Small commercial | 236.17 | 205.34 | 205.31 |

An independent Decimal calculation reconciled **51 monthly scenario bills and 816 itemized charges** from the saved imports and a separately transcribed rate ledger. All **149,472** fifteen-minute intervals from the 18 scenarios passed representative OpenDSS checks. The audit confirmed zero exports, energy balance and continuous battery state of charge. All 17 battery billing cycles proved both the primary cost objective and the minimum-cycling objective. Each cycle was optimized separately. The four matrix groups ran concurrently in about 47 seconds of wall time. Their six worker runtimes totaled approximately 131 seconds. [Independent audit receipt](../.cache/aep_tx_central/independent/rebill-receipt.json) · [Source digests](../.cache/aep_tx_central/independent/source-receipt.json) · [Annual case](../.cache/aep_tx_central/annual25/validation.json)

Browser acceptance restored a small-commercial account with June 30 delivery and a July 1 NEC bill, ran all three scenarios, named and saved the result, switched studies and reopened the saved result. The rerun reproduced the grid, PV and PV-plus-battery subtotals of $377.08, $334.71 and $334.71 for the browser’s illustrative constant-load, clear-sky example. Across the two runs, 12 CSVs were byte-identical and the weather table was numerically identical with different integer formatting. [Browser receipt](../.cache/aep_tx_central/browser-receipt.json) · [Saved comparison](../.cache/aep_tx_central/browser-results.jpg)
