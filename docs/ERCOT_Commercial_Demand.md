# ERCOT commercial accounts above 10 kW

In the local browser, choose a commercial site, its distribution utility and the plan assigned to the meter. The hypothetical examples have 18, 24 or 30 kW of peak native load. A measured study requires the actual service agreement, supply contract where applicable, meter history and complete 15-minute intervals in America/Chicago. All commercial plans below run grid-only. The distribution territory, retail supplier, state jurisdiction, system operator and wholesale price are separate inputs.

| Distribution utility | Implemented commercial service | How demand enters the study |
| --- | --- | --- |
| Oncor | Ambit TSC 12/24-month, secondary above 10 kW | Peaks over 20 to below 50 kW require the assigned annual load factor. Current NCP, prior eleven peaks and the applicable load-factor band set separate distribution, transmission and rider amounts. [Oncor delivery](Oncor_Commercial_Plans.md) |
| CenterPoint Houston | Ambit TSC 12/24-month, secondary above 10 **kVA** | Current 15-minute maximum kVA, without a historical ratchet. Enter the metered monthly kW and kVA maxima for the same grid-only readings, or a documented constant true interval power factor. A monthly average power factor does not establish the kVA maximum. [Houston delivery](CenterPoint_Houston_Demand.md) |
| AEP Texas Central | Ambit TSC 12/24-month, secondary above 10 kW, cycle 31 | Current peak kW for distribution and specified riders. TC-3, restoration, ADFIT and June nuclear decommissioning use the greater of current demand and 80% of the highest prior eleven peaks. Confirm legacy Central territory, phase availability and rider classification. [Central delivery](AEP_Texas_Central_Demand.md) |
| Texas-New Mexico Power | Ambit TSC 12/24-month, secondary above 5 kW, cycle 99 | Annual load-factor assignment for the service billing year, prior eleven peaks and an 80% ratchet where applicable. The service month and delivery invoice can fall in different years. [TNMP delivery](TNMP_Texas_Demand.md) · [Ambit EFLs](TNMP_Texas_Business_Retail.md) |
| Austin Energy | Inside-city Secondary Voltage 2 | Prior June–September average monthly demand of 10 to under 300 kW sets the class. Current 15-minute billed kW sets demand and regulatory charges. Each cycle requires documented qualifying peak power factor. [Austin SV2](Austin_Energy_SV2.md) |
| CPS Energy | General Service PL | Existing demand-metered tariff. Summer demand and the 80% winter floor from the preceding summer are retained. Positive-use cycles with unresolved binding minimum treatment are blocked. [CPS rules](CPS_Energy_Eligibility.md) |
| Pedernales Electric Cooperative | Single-phase SP1 and three-phase SP3 Small Power | Both carry eleven previous monthly maximum **hourly** demands into the 50 kW classification review. Three-phase service uses the common Small Power rate through February 2025 and the separate three-phase schedule thereafter. [PEC rates](PEC_Texas_Rates.md) |
| CoServ | Commercial below 35 kW | Existing assigned Commercial class supports measured 15-minute peaks above 10 and strictly below 35 kW. The historical Industrial demand, ratchet, power-factor and minimum rules for 35 kW and above remain unverified. [CoServ account rules](CoServ_Texas_Accounts.md) |

## Dates and supplier prices

The municipal and cooperative examples above cover complete service months January 2025 through November 2026, subject to each utility's billing-date, meter and eligibility rules. December 2026 was incomplete at review. The four competitive delivery territories use signed Ambit May 10, 2025 editions. The 12-month contract charges $0.129/kWh and the 24-month contract $0.115/kWh, plus a $9.99 fee strictly below 1,250 kWh per bill. Prevailing delivery charges pass through separately. Verify a single, unaggregated account's prior 12-month peak below 50 kW and actual term dates. The simulator also limits modeled native peaks to below 50 kW. Input and catalog dates describe the historical cohort, without assuming renewal. [Central 12-month EFL](https://mediaserver.ambitenergy.com/Media/Get/TSC1YTCNG12_555_288_1/EN) · [Central 24-month EFL](https://mediaserver.ambitenergy.com/Media/Get/TSC24MTCNG24_557_288_1/EN) · [Commercial terms](https://mediaserver.ambitenergy.com/Media/Get/TSCTermsOfService/EN)

| Verified complete service months for May 2025 cohort | 2025 | 2026 on the 24-month term |
| --- | --- | --- |
| Oncor | Jun–Nov | Jan–Oct |
| CenterPoint Houston | Jun–Aug, Oct–Nov | Jan, Mar–Oct |
| AEP Texas Central | Jun–Dec | Feb–Jun, Sep–Nov |
| TNMP | Jun–Jul, Sep–Dec | Jan, Mar–Jul, Sep–Oct |

The 12-month cohort has the same verified months through April 2026. Gaps in the table block billing. The Houston restoration refund terminated October 1, 2025. Removing the expired credit also corrects October and November delivery for existing residential and small-secondary plans. [Filed refund chronology and reconciliations](CenterPoint_Houston_Demand.md)

The three new competitive-territory pairings report recurring pretax subtotals. Oncor retains its independently documented tax profiles. CPS, PEC and CoServ show recurring subtotals with their local exclusions. Austin SV2 includes the modeled inside-city electric taxes.

## Targeted acceptance on December 2, 2026

The frozen development engine was `1ca814f1cbf1781ea481fc1f7bb61459e461c857b395f1787c966faa1e25bf87`, with frontend `870e02552f397fc0148bac510c7d017d2754a1f23d8ea9dc11d4ce144132f357`. The focused launcher recorded **987 passing tests** in 75.41 seconds. Test paths, source and dependency hashes are in `.cache/ercot_commercial/focused/report.json`. GUI and full-release testing were excluded under the targeted policy.

The 23 selected historical cases comprised **27 scenarios and 201,708 representative OpenDSS quarter-hour interval checks**, with zero interval failures. The matrix completed in 75 seconds of wall time, overlapping the focused run. The electrical replay uses its own representative circuit and assumed load power factor. Houston billing uses the account's documented kVA method. Full-year and year-to-date results are separate from the selected-month electrical evidence below.

| Grid-only example | January–December 2025 | January–November 2026 |
| --- | ---: | ---: |
| Austin SV2, 30 kW reference peak, complete modeled electric bill | $14,704.84 | $13,729.18 |
| PEC three-phase Small Power, 24 kW reference peak, recurring subtotal | $10,864.94 | $10,223.45 |

For each new Ambit territory, the historical selection exercised the 12-month plan for June 2025 and the 24-month plan for October 2025 and April and October 2026. These are selected months because signed offers and filed delivery cycles leave gaps in the calendar. Oncor exercised the September 2025 and October 2026 load-factor and ratchet regimes. CPS PL, CoServ COM and PEC SP1 exercised an 18 kW October 2025 office. The Houston refund correction was replayed for October 2025 NEC small commercial and November 2025 NEC residential, each grid-only, PV-only and PV with storage.

A separate Decimal calculation using filed coefficients and saved interval data reconciled **57 monthly bills** across all eight utilities. Of these, 23 were Austin SV2 bills, 23 were PEC three-phase Small Power, two were Oncor and nine covered the three other competitive territories and the three existing commercial controls. Additional unit benchmarks exercise a binding ratchet, the 1,250 kWh low-use fee boundary, dated meter assignments and changing kW/kVA relationships. Private receipts are in `.cache/ercot_commercial/acceptance.json`, `.cache/ercot_commercial/independent/rebill-receipt.json`, `.cache/ercot_commercial/independent/pec3.json`, `.cache/ercot_commercial/oncor-independent.json` and `.cache/austin_sv2/independent.json`.

One Houston browser pass restored the 24-month Ambit plan, submitted a 24 kW office with a separately recorded 28 kVA maximum, rendered the **$2,365.91** subtotal for 17,856 kWh, saved the named result and reopened it from history. Saved account, cycles and bill matched the original. The selected worker tests checked CSV and ZIP bytes. See `.cache/ercot_commercial/browser-receipt.json`. Earlier utility reports retain their original engine and validation scope.
