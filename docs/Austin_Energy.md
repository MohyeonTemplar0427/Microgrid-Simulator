# Austin Energy inside-city electricity studies

The local browser offers Austin Energy’s standard **Residential**, **Secondary Voltage 1 (SV1)** and **Secondary Voltage 2 (SV2)** grid-only plans. Austin Energy supplies and delivers the electricity. The study uses the America/Chicago clock and identifies ERCOT as the grid operator. Wholesale prices play no part in these retail bills. [Approved Austin Energy rates](https://austinenergy.com/rates/approved-rates-schedules)

## Choosing an account

| Plan | Who qualifies for this implementation | How the electric bill is calculated |
| --- | --- | --- |
| Residential (RES) | A confirmed ordinary inside-city residential account with the standard city residential tax treatment | A customer charge, four increasing energy tiers, the base PSA and signed administrative adjustment, regulatory and community benefit charges, and 1% city sales tax. |
| Secondary Voltage 1 (SV1) | An established, ordinary taxable inside-city secondary account in the Austin and Capital Metro tax districts. Confirm Austin Energy’s annual assignment and the four June–September demands from the preceding year. Their average must be strictly below 10 kW. | A customer charge and flat energy charge, the two PSA lines, regulatory and community benefit charges, and separate state, city and transit taxes. The monthly bill has no demand charge. |
| Secondary Voltage 2 (SV2) | Austin-assigned taxable secondary account with a prior June–September mean peak of at least 10 and below 300 kW, with documented meter power factor ≥0.90 at the cycle peak. | Customer, demand and energy charges, PSA, community benefits, regulatory demand charge and taxes. Both demand-based lines use the highest 15-minute kW in the cycle. |

Rates apply to all usage on the **rendered bill date**. For example, September 2026 consumption billed October 2 uses the October schedule. All three plans accept complete, regular calendar months from January 2025 through November 2026. The commercial plans also accept documented ordinary 30- or 31-day off-calendar cycles with confirmed meter reads and one full customer charge. A qualifying January 2025 bill can start with a December 2024 opening read. The dated rate evidence also covers a November cycle billed on December 1 or 2. [Monthly rates and original sources](Austin_Energy_Rates.md) · [Account, meter and tax rules](Austin_Energy_Base.md)

### Net power supply adjustment

| Rendered bill date | Filed PSA ($/kWh) | Administrative adjustment ($/kWh) | Net ($/kWh) |
| --- | ---: | ---: | ---: |
| January–April 2025 | 0.05322 | −0.00987 | 0.04335 |
| May–October 2025 | 0.05322 | −0.01204 | 0.04118 |
| November 2025 | 0.04118 | 0.00000 | 0.04118 |
| December 2025–September 2026 | 0.04118 | −0.00206 | 0.03912 |
| October 1–December 2, 2026 | 0.03912 | 0.00000 | 0.03912 |

The two PSA lines remain individually visible when a fiscal-year reset leaves their sum unchanged. Each community benefit component is rounded to cents before the taxable subtotal is calculated. Independent arithmetic using the billed quantities and rendered-month rates reproduces two filed SV1 statements at 2,215 and 2,619 kWh. These are arithmetic benchmarks. Historical interval studies use hypothetical calendar reads. The statements total **$264.69 and $305.76**. The first statement includes a 10.17 kW monthly peak on an SV1 account. Austin Energy’s October 2026 residential example at 860 kWh reproduces the published **$121.94** total, with two offsetting penny differences in the published itemization. [SV1 statements, pages 10 and 14](https://interchange.puc.texas.gov/Documents/57900_10_1517291.PDF) · [Residential example](https://austinenergy.com/rates/residential-rates)

The historical electrical example uses 120/240 V single-phase secondary service for Residential and SV1, and 480 V three-phase service for SV2. Actual site phase and voltage must be entered separately. A 208 V three-phase SV1 account can receive an electric bill, but its electrical replay is reported as unsupported. [Austin Energy commercial service drawing, figure 1-23](https://austinenergy.com/-/media/project/websites/austinenergy/contractors/designcriteriamanual.pdf#page=159)

The ordinary SV2 implementation requires peak-interval utility power factor of at least 0.90 in each cycle. Lower readings require Austin’s power-factor correction, with additional evidence needed on adjusted billing-demand precision. Demand-billed solar uses a distinct Value of Solar rider. [SV2 rates, eligibility and bill checks](Austin_Energy_SV2.md)

## Solar and storage eligibility

Residential and SV1 can qualify for the non-demand Value of Solar rider. Eligible metered PV production earns **9.91¢/kWh** through September 2026 and **12.89¢/kWh** from October 2026. Austin bills whole-site consumption at the ordinary rate, then applies a dollar credit for metered PV production. Unused dollars carry forward on the same account and are forfeited when service ends. The published solar illustration records 1,026 kWh delivered, 394 kWh received and 763 kWh of PV generation. That gives 1,395 kWh of billable use and a $75.61 production credit. [Austin Energy solar bill explainer](https://austinenergy.com/-/media/project/websites/shared/pdfs/green-power/billexplainer_solar.pdf) · [Historical rates and credit rules](https://austinenergy.com/green-power/solar-solutions/value-of-solar-rate/FAQs)

A battery requires the utility-approved metering configuration for the installation. Stored energy discharged later earns no second solar credit. The regional study currently bills import and export registers. Executable solar and storage studies also need the separate eligible production register and the opening and closing dollar-credit balance. Both plans therefore expose grid-only operation. [Eligibility, interconnection and evidence](Austin_Energy_Eligibility.md)

## Validation on December 2, 2026

The frozen development engine was `8b69051fcfc1eeec61b5edfb50c719a52dba487b9f4bc703aed470a05a476c55`. All **94 focused tests passed**. The selection covered monthly sources, tier and class thresholds, Decimal half-cent boundaries, fixed-profile numeric/symbolic parity, tax rounding, DST, missing intervals, equipment rejection, historical driver selection, and queued-worker CSV/ZIP and saved-request round trips. JavaScript syntax and diff checks passed. The full release suite, unrelated utility matrices and native GUI were outside this targeted run. [Candidate fingerprints](../.cache/austin_energy/pin.json) · [Focused report](../.cache/austin_energy/verified/focused/report.json)

| Hypothetical grid-only account, tax included | Full-year 2025 | January–November 2026 |
| --- | ---: | ---: |
| Residential | $1,865.15 | $1,746.69 |
| SV1 | $2,886.91 | $2,691.81 |

Both accounts used deterministic synthetic native loads, regular calendar reads and a representative single-phase circuit. The independent Decimal calculation reconciled **46 monthly bills and 529 charge lines** to the saved artifacts. Every one of the **134,208** quarter-hour observations passed the representative OpenDSS audit. The two historical groups ran concurrently in about 49 seconds of wall time. An earlier 208 V three-phase commercial example correctly produced an unsupported electrical result. Its evidence remains attached to its original engine. [2025 matrix](../.cache/austin_energy/verified/annual25/validation.json) · [2026 matrix](../.cache/austin_energy/verified/ytd26/validation.json) · [Independent bill and interval audit](../.cache/austin_energy/independent/rebill-receipt.json)

The browser pass restored the October SV1 example, displayed the annual class rule and Value of Solar terms, submitted a new simulation, saved it, opened the residential result and reopened the saved **$259.64** commercial result. All seven CSV tables matched the original run byte for byte. [Browser receipt](../.cache/austin_energy/verified/browser-receipt.json) · [Reopened result](../.cache/austin_energy/verified/browser-results.jpg)
