# CoServ Electric, North Texas

The 18 kW Commercial example and the historical Industrial evidence gap are recorded in the eight-utility validation report. [ERCOT commercial coverage](ERCOT_Commercial_Demand.md)

The regional browser and queued worker support two grid-only schedules from Denton County Electric Cooperative, doing business as CoServ Electric. The Standard Residential schedule (§202.1) covers an assigned domestic meter. The Commercial schedule (§202.4) covers the modeled ordinary business account with one meter, one delivery point and maximum demand below 35 kW. Both require separately documented CoServ service and eligibility for the securitization charge. ERCOT identifies the grid operator. The member pays CoServ's bundled retail rates. [CoServ tariff and schedules](https://www.coserv.com/about/tariffs-and-filings/)

## Bill calculation and coverage

The output is a recurring-charge subtotal. It adds a monthly customer charge, a base energy charge, the signed Power Cost Recovery Factor (PCRF) and the Securitized Charges Recovery Factor (SCRF). Each of the last three uses delivered kWh. A negative PCRF reduces the bill. Local taxes and franchise charges, capital credits and account-specific adjustments can change the amount due. [CoServ's bill explanation](https://www.coserv.com/help/how-is-my-electric-rate-calculated/)

| Effective service period | Residential customer / month | Residential base / kWh | Commercial customer / month | Commercial base / kWh |
| --- | ---: | ---: | ---: | ---: |
| January–October 2025 | $10 | $0.127400 | $25 | $0.136943 |
| November 2025–November 2026 | $15 | $0.123281 | $30 | $0.133524 |
| From December 1, 2026 | $20 | $0.123281 | $40 | $0.133524 |

The two factors have dated evidence for each billing month from January 2025 through November 2026. December's published customer charges can be looked up separately. A December 2026 subtotal remains blocked pending independent evidence for its monthly factors. [2025 rate change](https://www.coserv.com/2025notice/) · [December 2026 rate change](https://www.coserv.com/about/tariffs-and-filings/2026-electric-notice/) · [Monthly source ledger](CoServ_Texas_Rates.md)

For a historical study, enter the complete calendar service cycle, its designated billing month and its statement date. The base tariff covers the service dates. The month's posted recovery factors apply to the bill. A separate billing month can be used when the accounts and base tariff meet the documented conditions. Split or prorated base-rate transitions remain outside the supported scope. No wholesale node, optional rate, on-site generation, storage or export credit enters the subtotal.

Commercial studies check every 15-minute native-demand interval against the strict 35 kW ceiling in addition to verifying the assigned rate. Exactly 35 kW blocks the study. There is no demand-charge line on this schedule. Both classes have a 240 V single-phase representative OpenDSS circuit. Commercial studies can also use the 480 V three-phase circuit. Three-phase residential billing carries an explicit unsupported electrical result. [Commercial rate](https://www.coserv.com/service/commercial/commercial-rates/) · [Account requirements](CoServ_Texas_Accounts.md)

## Validation

The December 2, 2026 acceptance run used engine `30f93d6014ae724d887bfc0ddca10b216332f3456b8918c7e32ee357b780d428` and frontend `3f93ba2e90e6e5b285255f58c7e069fae0f65b3e4a7fcfd859671615fae68c6d`. The focused launcher passed 99 tests, including eligibility, boundary dates, DST, the queued worker and CSV/ZIP exports. Four grid-only historical studies passed all 134,208 representative quarter-hour OpenDSS checks. Independent Decimal rebilling matched all 46 monthly subtotals and 184 component lines. The loads and account assignments are hypothetical.

| Grid-only recurring charges | Full-year 2025 | January–November 2026 |
| --- | ---: | ---: |
| Standard Residential | $1,826.92 | $1,661.34 |
| Commercial below 35 kW | $3,469.90 | $3,130.87 |

All eight of CoServ's published before/after residential rate-change examples reconciled. A separate 983 kWh member bill reproduced both recovery-factor lines. Its printed base energy charge is one cent below the amount calculated from its printed determinants. See the [independent benchmarks](CoServ_Texas_Benchmarks.md).

The local browser restored the Commercial account, displayed its demand limit, SCRF eligibility and December rate change, and submitted the October 2026 study. After saving the result, switching to Residential and reopening Commercial, the itemized table showed $30.00 customer, $270.65 base, −$26.35 PCRF and $9.12 SCRF, totaling $283.42. All seven CSV tables matched the original run byte-for-byte.

Private evidence is in `.cache/coserv_tx/`. See the [fingerprints](../.cache/coserv_tx/pin.json), [dated source hashes](../.cache/coserv_tx/rates/sources.json), [focused tests](../.cache/coserv_tx/focused/report.json), [2025 matrix](../.cache/coserv_tx/annual25/validation.json), [2026 matrix](../.cache/coserv_tx/ytd26/validation.json), [independent rebill](../.cache/coserv_tx/independent/rebill-receipt.json) and [browser receipt](../.cache/coserv_tx/browser-receipt.json). The two matrices ran concurrently, taking 50.8 and 49.4 seconds respectively. The focused tests took 9.8 seconds. The targeted scope excludes the full release suite, unrelated historical matrices and desktop GUI tests.
