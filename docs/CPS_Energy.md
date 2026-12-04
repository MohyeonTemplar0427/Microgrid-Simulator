# CPS Energy electricity studies in San Antonio

The 18 kW PL case and its independent October 2025 bill reconciliation are recorded in the eight-utility validation report. [ERCOT commercial coverage](ERCOT_Commercial_Demand.md)

Select **CPS Energy · San Antonio** and the account’s assigned Residential Electric (RE) or General Service (PL) rate. CPS provides bundled retail electricity and distribution service. The local browser shows ERCOT as the grid operator and leaves the wholesale pricing location unassigned. Results itemize recurring electric charges before taxes, separate assessments and city services. [CPS rate schedules](https://www.cpsenergy.com/content/corporate/en/about-us/who-we-are/rates.html)

## Rate plans

| Plan | Supported study | How CPS bills usage |
| --- | --- | --- |
| Residential Electric (RE) | Grid only, approved non-export PV, or approved non-export PV with solar-charged storage | Monthly service and energy charges, plus a summer charge on usage above 600 kWh. Fuel and regulatory adjustments use the CPS-assigned billing month. |
| General Service (PL) | Ordinary demand-metered small commercial, grid only | The highest 15-minute import determines summer demand. From October through May, billing demand is at least 80% of the preceding summer’s highest measured demand. Each kW above 5 increases both the first energy block and the standard minimum. A seasonal capacity charge applies above 600 kWh. |

Both plans have verified adjustments for **January 2025 through November 2026**, the 23 completed months reviewed on December 2, 2026. Every monthly figure matched at least two CPS publications. The base schedules took effect February 1, 2024. The fuel factor already includes the relevant recovery components. The separately shown regulatory factor is the plan’s published combined adjustment less system fuel. [Monthly ledger and source hashes](CPS_Energy_Rates.md) · [Base charges and equations](CPS_Energy_Base.md)

## Account requirements

The initial scope covers an established account within San Antonio city limits, at one standard 120/240 V single-phase meter. Use complete calendar months with actual reads, an independently confirmed CPS billing month and ordinary unprorated charges. A documented later invoice retains the factors for the assigned billing month. Off-calendar routes, estimated reads, special rates, discounts and higher contractual minimums require separate support. Published CPS sample bills include off-calendar routes. [Eligibility and example bills](CPS_Energy_Eligibility.md)

- **RE** covers an individually served dwelling used exclusively for residential purposes. For solar and storage, confirm the exact customer-owned installation, metering, permission to operate and zero-export operation. This study supports up to 25 kW of combined AC output, with batteries charged only by PV. Credits and incentive programs are excluded.
- **PL** requires a demand meter, dated summer peak history where applicable, and confirmation that no power-factor adjustment applies. CPS restricts use of another electric source under ordinary PL. Accounts billed without a demand meter and commercial PV or battery configurations are outside this scope. A low-use month is blocked when the ordering of the minimum bill and the monthly adjustments would change the amount due.

## Validation on December 2, 2026

The frozen development engine was `7be893bd49390f57616083364c8bf7cc33621607f819064639e744715bd683ca` and the frontend fingerprint was `3ec424a097edfb235788cbf6406b8122f685e79210875b6abda4bdd7f8393a51`. All **236 targeted tests passed**. The selection includes dated adjustments, bill benchmarks, numeric and symbolic arithmetic, thresholds, DST, missing data, account and equipment rejection, browser serialization, a queued worker, save/reopen, and matching CSV and ZIP contents. The existing browser renders the two plans from their catalog definitions. Broader release, unrelated utilities’ matrices and desktop GUI checks were outside this run. [Candidate fingerprints](../.cache/cps_energy/pin.json) · [Focused validation report](../.cache/cps_energy/focused/report.json)

The historical reference accounts used explicitly hypothetical, regular month-end meter reads and invoices, synthetic native profiles and 15-minute intervals. Residential PV used San Antonio ERA5 weather. Commercial PL used a documented hypothetical opening summer demand history. All entries below are recurring pretax electric charges in dollars.

| Service period | RE grid only | RE with PV | RE with PV and battery | PL grid only |
| --- | ---: | ---: | ---: | ---: |
| Full-year 2025 | 1,718.26 | 1,370.22 | 1,362.05 | 4,240.63 |
| January–February 2026 | 294.69 | 236.75 | 234.52 | 734.00 |
| September–October 2026 | 306.17 | 242.80 | 241.53 | 758.90 |

An independent Decimal calculation reproduced three published CPS bill illustrations and reconciled all **64 monthly scenario bills and 384 itemized charges** from saved results. All **186,240** intervals across the 12 scenarios passed the representative OpenDSS checks. The audit confirmed zero exports, continuous battery state of charge and all 16 cycle-level cost and minimum-cycling proofs. The three historical groups ran concurrently in about 71 seconds of wall time. Their six worker runtimes summed to about 138 seconds. [Independent audit](../.cache/cps_energy/independent/rebill-receipt.json) · [Annual](../.cache/cps_energy/annual25/validation.json) · [Winter](../.cache/cps_energy/winter26/validation.json) · [Autumn](../.cache/cps_energy/autumn26/validation.json) · [Weather source and coordinates](../.cache/cps_energy/weather/weather-input-manifest.json)

Browser acceptance verified the commercial grid-only result and restored the four dated summer peaks. The residential example then restored, ran, saved and reopened with grid-only, PV and PV-plus-battery subtotals of $105.12, $71.38 and $67.28. This browser example used a separate hypothetical July load and clear-sky conditions. All 13 downloaded-table artifacts had matching values across its two runs. [Browser receipt](../.cache/cps_energy/browser-receipt.json) · [Saved result screenshot](../.cache/cps_energy/browser-results.jpg)
