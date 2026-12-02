# CoServ Electric grid-only billing benchmarks

## Published Standard Residential statement

CoServ’s sample bill dated December 4, 2025 shows 983 billed kWh on a Standard Residential meter read from October 28 to November 25. The printed electric service total is $134.69. A separate $43.31 for gas brings the amount due to $178.00. The printed meter readings of 91,444 and 92,427 reconcile to the 983 billed kWh at a meter multiplier of one. [CoServ sample, statement detail on PDF page 3](https://coserv.canto.com/direct/document/88hph60ov56vr1b9tt3sch7b1u/1nviqKX3QbdYfVfQPbla7xjqcmg/original?content-type=application%2Fpdf&name=12-2025_web_HowToReadYourBillInsert.pdf#page=3)

| Electric component | Determinant | Printed | Independent rebill |
| --- | --- | ---: | ---: |
| Customer charge | One meter | $15.00 | $15.00 |
| Energy charge | 983 × $0.123281/kWh | $121.18 | $121.19 |
| Power Cost Recovery Factor (PCRF) | 983 × −$0.015/kWh | −$14.75 | −$14.75 |
| Securitized Charges Recovery Factor (SCRF) | 983 × $0.0049/kWh | $4.82 | $4.82 |
| Recurring electric subtotal | Sum of the four posted lines | **$126.25** | **$126.26** |

The base energy product is $121.185223, giving $121.19 under the simulator’s component half-up convention. The utility example leaves this one-cent difference unexplained. The sample’s $5.67 municipal franchise fee, $2.54 sales tax and $0.23 Operation Roundup donation reconcile its printed subtotal to $134.69. The example crosses the November 2025 tariff change, and CoServ prints one set of rates and no allocation. It establishes the published billing lines and their arithmetic. It does not establish a general allocation rule for transition cycles. [CoServ bill guide](https://www.coserv.com/help/understanding-your-bill/) · [2025 rate-change notice](https://www.coserv.com/2025notice/)

## November 2025 published comparison

CoServ held its example PCRF at −$0.010/kWh and its example SCRF at $0.0049/kWh to isolate the November 1, 2025 residential rate change. The old customer charge and energy rate were $10/month and $0.127400/kWh. The new charges were $15/month and $0.123281/kWh. All eight amounts below reconcile to the published comparison after rounding each line to cents. The comparison's assumed factors apply only to this example. [CoServ rate-change comparison](https://www.coserv.com/2025notice/)

| kWh | Previous residential subtotal | New residential subtotal |
| ---: | ---: | ---: |
| 500 | $71.15 | $74.09 |
| 1,000 | $132.30 | $133.18 |
| 1,227 | $160.06 | $160.01 |
| 2,000 | $254.60 | $251.36 |

For the corresponding Commercial comparison, the same publication specifies a change from $25/month and $0.136943/kWh to $30/month and $0.133524/kWh. At the same illustrative factors and 1,000 kWh, the independently calculated subtotals are $156.84 and $158.42. The public Commercial product description specifies maximum demand below 35 kW, one point of delivery and one meter. A test account needs documented class assignment in addition to a qualifying load profile. [CoServ 2025 changes](https://www.coserv.com/2025notice/) · [Commercial applicability](https://www.coserv.com/service/commercial/commercial-rates/)

## Recovery factors and December 2026 fixed charges

CoServ’s SCRF examples at $0.0045/kWh show $2.25, $4.50, $6.75 and $9.00 at 500, 1,000, 1,500 and 2,000 kWh. Its commercial illustration extends to $11.25 at 2,500 kWh. Its 1,350 kWh residential example yields $6.075, or $6.08. CoServ reviews the securitization factor at least every six months. The power-cost factor reflects wholesale cost changes and may change monthly. [CoServ securitization examples](https://www.coserv.com/about/tariffs-and-filings/securitization/) · [CoServ recovery factors](https://www.coserv.com/help/how-is-my-electric-rate-calculated/)

The December 1, 2026 notice changes the Standard Residential monthly customer charge from $15 to $20 and Commercial from $30 to $40. For otherwise identical usage and factors, the recurring subtotal rises by exactly $5 or $10, respectively. The notice confirms the fixed-charge change independently of any month's PCRF and SCRF. [CoServ December 2026 rate change](https://www.coserv.com/about/tariffs-and-filings/2026-electric-notice/)

## Independent rebill of the frozen historical studies

The independent calculation read archived CoServ tables and billing notices for the 23 completed billing months from January 2025 through November 2026. It used decimal arithmetic with half-up rounding by component and compared every rounded and unrounded component with both the worker's billing JSON and its exported CSVs. The inputs are hypothetical accounts with deterministic native demand profiles. Each selected commercial meter has independently specified class and SCRF eligibility, and every quarter-hour demand is below 35 kW.

| Study period | Residential subtotal | Commercial subtotal | Monthly bills | Component lines | Quarter-hours, both studies |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full-year 2025 | $1,826.92 | $3,469.90 | 24 | 96 | 70,080 |
| January–November 2026 | $1,661.34 | $3,130.87 | 22 | 88 | 64,128 |

All four studies passed. The audit matched 46 monthly subtotals and 184 lines. For all 134,208 saved timestamps it checked the local-time quarter-hour grid, native load against grid import, zero generation, storage and export, and each electrical replay's scheduled import and feasibility result. Engine `30f93d6014ae724d887bfc0ddca10b216332f3456b8918c7e32ee357b780d428` identifies these runs. [Private independent audit receipt](../.cache/coserv_tx/independent/rebill-receipt.json)
