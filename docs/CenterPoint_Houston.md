# CenterPoint Energy Houston Electric

The later commercial expansion covers secondary demand above 10 kVA and corrects the October–November 2025 restoration credit in the existing schedules. [ERCOT commercial coverage](ERCOT_Commercial_Demand.md)

Select Residential or Commercial under Site type, choose **CenterPoint Energy Houston Electric · Texas** in Electricity service, then select the Houston retail contract. The account's delivery utility, retailer, Texas jurisdiction and ERCOT grid identity are separate. The Houston weather site is illustrative. Each bill includes the dated source documents and the retail label's SHA-256.

| Site | Retail contract | Recurring supply charge before delivery |
| --- | --- | --- |
| Residential | 4Change One Rate 24, August 15, 2024 edition | $4.95/month plus 10.7319¢/kWh |
| Residential | 4Change One Rate 24, March 1, 2025 edition | $4.95/month plus 11.1203¢/kWh |
| Residential | NEC Co-op Energy variable, non-demand residential meter | $7.50/month plus the Houston label's energy charge for the actual retail bill date |
| Commercial | Ambit TSC 12-month or 24-month, May 10, 2025 editions | 12.90¢/kWh or 11.50¢/kWh, respectively, plus $9.99 when imports are strictly below 1,250 kWh |
| Commercial | NEC Co-op Energy variable, single-phase small commercial | $7.50/month plus the separately reconciled commercial bill-date energy charge. The supplier requires demand below 10 kW. |

The fixed offers require the signed version and actual service term. Their original labels can cover later service dates during that term. The 4Change plans require positive usage, e-Docs and the ordinary renewable selection. Ambit requires documented nonaggregated small-business enrollment. All four fixed entries support grid-only studies. [Houston retail sources and benchmark results](CenterPoint_Houston_Retail.md)

## Delivery dates and scope

The ledger covers ordinary non-export Residential Service (§6.1.1.1.1) and metered Secondary Service ≤10 kVA (§6.1.1.1.2). Verified complete service cycles are **January, March, May–August and October–November 2025**, plus **January and March–October 2026**. The other five cycles intersect mid-month changes with unresolved allocation. Each retail offer has its own coverage within these delivery periods. The browser lists fixed-contract windows assuming activation on the label date and variable windows assuming the retail bill is issued on the last service day. Actual bills require documented dates. [Delivery chronology and blocked changes](CenterPoint_Houston_Delivery.md)

For each study, the closing scheduled CenterPoint read and delivery invoice must fall on the last day of the selected full calendar cycle. The separately entered REP bill date controls NEC's supply price. Customer and metering charges appear once. The system itemizes applicable energy charges, temporary facilities, restoration charges and refund riders. Use fully paid, uncorrected accounts that qualify for the applicable geographic rider footprints. The output is a verified recurring subtotal before state and local taxes and separately billed assessments. [Dated delivery components](CenterPoint_Houston_Delivery.md)

## Commercial kVA evidence

Enter the actual CenterPoint classification and a record for each service month giving the highest current 15-minute kVA and the maximum across the previous eleven billing months. Exactly 10 kVA qualifies, subject to the utility assignment. After an exceedance the larger secondary schedule applies for at least twelve months. The supplied meter records must be consistent across overlapping periods.

The model also requires a documented lower bound on the native load's interval true power factor. An 8 kW load with a bound of 0.80 fits the 10 kVA study envelope. At 0.75 the bound would allow 10.67 kVA, so the study rejects it. This is a conservative check on simulated load. The meter's recorded apparent demand and assignment establish tariff eligibility. The representative circuit's power factor is independent. [Eligibility sheets and worked checks](CenterPoint_Houston_Eligibility.md)

## Solar and storage

NEC supports grid-only, non-export PV and PV with storage charged only from solar. Supply the effective CenterPoint permission to operate, the retailer's confirmation that ordinary import billing continues for the exact installation, and evidence that restoration charges apply only to metered imports. Some on-site generators can owe charges on self-consumed output. Their treatment and export buyback require separately verified terms. The fixed contracts' solar and storage billing remains unverified. [CenterPoint interconnection process](https://www.centerpointenergy.com/en-us/Services/Pages/DGAP-FAQs.aspx?au=res&sa=HO) · [NEC buyback terms](https://neccoopenergy.com/for-members/buyback/)

## Targeted validation

The candidate based on `ad4fa97` has engine ID `a2a3f6e49d801809374077e537e632e255957bd56bb9a7de0254647e2d9821cd` and frontend fingerprint `a75ac314351c3a0801af5de5c5f69be2760ad8510b592d2ba982556bc28b167d`. The private evidence directory is `.cache/centerpoint_tx/`. Its `pin.json` also identifies the tests and validation tools.

The focused launcher passed 376 tests covering Houston's delivery and retail ledgers, exact kVA and contract boundaries, spring and fall DST, missing intervals, counterfactuals, queued runs, saved settings, exported tables and the affected Oncor and regional contracts. The changed browser script passed its JavaScript syntax check. Desktop GUI tests and the full release suite were excluded under the targeted policy. The 114 source-label price examples reconciled at the issuers' published precision. [Focused report](../.cache/centerpoint_tx/frozen_focused/report.json)

The historical selection uses hypothetical enrolled customers, synthetic native loads and Houston ERA5 weather for PV. June 2025 exercises all six entries. March 2026 exercises both NEC classes across the spring clock change and the new restoration riders. October 2026 exercises the March 2025 4Change label and the 24-month Ambit agreement across the later delivery rates. The gaps in the tariff chronology prevent a continuous 2025 study. [Weather source and retrieval hashes](../.cache/centerpoint_tx/weather/weather-input-manifest.json)

| Historical period | Studies | Scenario bills | 15-minute OpenDSS checks passed |
| --- | ---: | ---: | ---: |
| [June 2025](../.cache/centerpoint_tx/june25/validation-summary.json) | 6 | 10 | 28,800 |
| [March 2026](../.cache/centerpoint_tx/march26/validation-summary.json) | 2 | 6 | 17,832 |
| [October 2026](../.cache/centerpoint_tx/oct26/validation-summary.json) | 2 | 2 | 5,952 |
| Total | 10 | 18 | 52,584 |

Independent Decimal rebilling reconciled all 327 itemized charges and credits to the exported subtotals. It checked the source-label hashes, interval energy balance, zero exports and battery state of charge. Ten grid-only scenarios used direct billing. The solver proved the primary bill objective for all eight solar scenarios and the secondary minimum-cycling objective for all four battery scenarios. The electrical checks cover every interval in each selected study on the representative circuit. [Independent rebill receipt](../.cache/centerpoint_tx/independent/rebill-receipt.json)

One local-browser pass restored the June 2025 NEC commercial account, displayed the kVA and power-factor evidence, submitted the study, rendered all three results, then saved and reopened the named run. The two stored requests agreed on every field except the study name. The browser example used an illustrative constant 3.5 kW load and clear-sky PV. The recurring subtotals were $359.73 grid-only, $317.14 with PV and $317.14 with PV and storage. [Browser receipt](../.cache/centerpoint_tx/browser-receipt.json) · [Saved view](../.cache/centerpoint_tx/browser-acceptance.jpg)
