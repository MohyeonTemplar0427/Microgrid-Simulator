# Austin Energy inside-city electric billing

Austin Energy bundles electricity supply and delivery at the meter. The rendered bill date selects the customer charge, energy rates, base Power Supply Adjustment (PSA), signed administrative PSA adjustment, regulatory charge and community benefit rates. A September meter period billed in October therefore uses October's schedule for the full cycle. The simulator keeps the service interval, assigned billing month and print date separately. [Dated tariff ledger](Austin_Energy_Rates.md)

| Account fact | Residential | Secondary Voltage 1 |
| --- | --- | --- |
| Premises | One individually metered dwelling used for domestic purposes inside Austin | One ordinary, private, metered commercial service inside Austin |
| Tariff identifier used by the simulator | RES | SV1 |
| Service voltage | Below 12,470 V line to line | Below 12,470 V line to line |
| Energy price | Four marginal blocks ending at 300, 900 and 2,000 kWh, then the final rate | One energy rate per kWh |
| Demand | No monthly demand charge | No monthly demand charge. The previous summer's average establishes eligibility for the annually assigned class |
| Ordinary sales taxes modeled | City of Austin 1% | Austin 1%, Capital Metro 1%, Texas 6.25%, individually calculated |
| Meter periods | Completed regular calendar months | Completed regular calendar months or documented regular 30–31-day whole-day periods between actual meter readings |

Austin assigns the commercial class for bills rendered from January 1 using the average of the previous June, July, August and September monthly peak readings. The average must be strictly below 10 kW. An individual monthly peak can exceed 10 kW. The simulator requires a utility assignment reference for the bill year and four measured values used for that assignment. New accounts with an estimated assignment, unmetered pole equipment, public-facility discounts, other riders, nonstandard taxes and generation or storage require separate treatment. [FY25 electric tariff, General Service](https://services.austintexas.gov/edims/document.cfm?id=439046) · [Commercial rates](https://austinenergy.com/rates/commercial-rates)

The City defines a billing cycle as approximately 30 days between successive meter readings. The commercial statements independently establish the regular fixed charge for 30- and 31-day cycles. For an off-calendar SV1 study, the account holder must confirm that whole local 15-minute intervals align with the successive readings, that the bill has one full customer charge, and that the supplied statement month and print date match the bill. Enter service from the opening read through the calendar day preceding the closing read. For example, a January 12 to February 12 read pair covers January 12–February 11 under this convention. Irregular, prorated, initial, final and partial-day cycles require separate verification. [Austin City Code §§ 15-9-1, 15-9-131 and 15-9-132](https://library.municode.com/tx/austin/codes/code_of_ordinances?nodeId=TIT15UTRE_CH15-9UTSERE) · [Filed meter statements](https://interchange.puc.texas.gov/Documents/57900_10_1517291.PDF)

The standard modeled sale includes the ordinary recurring electric charges and applicable sales tax. Austin Energy documents overlapping municipal and transit boundaries, so real accounts must confirm their actual electric tax profile from a dated statement or jurisdiction record. Non-electric City services, past-due balances, deposits and one-time charges fall outside the electric service being modeled. [City utility tax audit](https://services.austintexas.gov/edims/document.cfm?id=292916) · [Texas Comptroller local tax guidance](https://comptroller.texas.gov/taxes/publications/94-105.php)

## Filed and published grid-only benchmarks

Two filed SV1 bills show the printed service charges and sales taxes. The table uses the ordinary metered electric section only. The simulator uses the dated rates and keeps the signed PSA adjustment separate. It rounds each taxable service component, including assistance, lighting and energy efficiency, to cents before applying each tax percentage to the resulting subtotal. The published demand and kWh establish the benchmark. The test constructs a 15-minute profile with those monthly quantities because the exhibit does not publish interval measurements. [PUCT docket 57900, filing 10, PDF pp. 9–10 and 13–14](https://interchange.puc.texas.gov/Documents/57900_10_1517291.PDF)

| Account / rendered date | Meter reads or example usage | Taxable electricity | Austin tax | Capital Metro tax | Texas tax | Electric total |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| SV1, January 16, 2025 | December 12–January 12, 2,215 kWh, 10.17 kW | $244.51 | $2.45 | $2.45 | $15.28 | **$264.69** |
| SV1, February 18, 2025 | January 12–February 12, 2,619 kWh, 7.11 kW | $282.47 | $2.82 | $2.82 | $17.65 | **$305.76** |
| Residential, October 2026 rate example | 860 kWh | $120.73 | $1.21 | — | — | **$121.94** |

In the October residential example, Austin's displayed Tier 2 line is $30.22 for 560 kWh. Its published unit rate of $0.05395 gives $30.21 after rounding. The displayed community-benefit total is $9.43, while separately rounded rates give $3.57 + $2.34 + $3.53 = $9.44. The two differences offset. The filed commercial bills independently confirm component rounding at usage levels where applying the total community-benefit rate would miss by a cent. [Austin residential rate and example](https://austinenergy.com/rates/residential-rates) · [Billing tests](../test/test_austin_energy.py)

The full-calendar study range is January 2025 through November 2026. A January 2025 commercial closing read can include service in December 2024. A complete November 2026 cycle can use a December 1 or 2 print date. Each bill must fall within the published rendered-date ledger and its December 2 review cutoff. [Monthly rates](Austin_Energy_Rates.md) · [Solar and storage eligibility](Austin_Energy_Eligibility.md)
