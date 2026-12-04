# PEC flat-rate account requirements

The catalog covers Residential, Farm and Ranch (RFR) and single- or three-phase Small Power (SP1 and SP3). The service provider and seller are Pedernales Electric Cooperative. ERCOT operates the grid. The adapter bills one established secondary meter on standard grid-only service. RFR and SP1 model 240 V single-phase service. SP3 models 480 V three-phase service. PEC documents other service configurations separately. [PEC tariff and business rules](https://mypec.com/wp-content/uploads/tariff/Tariff_and_Business_Rules.pdf)

## Premises and meter evidence

| Input | Evidence needed |
| --- | --- |
| Rate and assignment dates | A PEC bill or rate notice identifying the meter's assigned flat-rate class, phase and premises use. The assignment dates must cover every service day in the study. |
| RFR use | A qualifying private dwelling, multifamily dwelling or small-scale agricultural facility such as a water well. A commercial lodging use, including a short-term vacation or RV rental, requires separate classification. |
| Small Power use | An eligible location built for commercial use with documented service phase and Small Power assignment. A low modeled load alone cannot establish a member’s class. |
| Meter cycle | A regular full calendar month in America/Chicago with one availability charge and complete consecutive quarter-hour readings. Supply the actual bill issuance date and cycle evidence. Apply each rate to the verified service month. |
| Grid-only service | No solar, storage, exports, renewable-energy rider, community solar or optional rate. Record delivered kW after the actual meter multiplier. |

A hypothetical example explicitly declares the assumed class, full calendar read cycle and eleven previous monthly peaks of 6 kW for SP1 or 24 kW for SP3. The ordinary account form leaves the confirmations and references for the user. [Residential schedule](https://mypec.com/wp-content/uploads/tariff/Tariff_and_Business_Rules.pdf#page=56) · [Small Power schedule](https://mypec.com/wp-content/uploads/tariff/Tariff_and_Business_Rules.pdf#page=71)

## Small Power demand and reclassification

PEC uses the highest **hourly** interval demand in each billing cycle. For a meter with documented clock-hour alignment, the simulator averages four consecutive 15-minute kW readings per elapsed hour and retains the monthly maximum. The repeated fall hour appears twice. At the opening of a study, supply the eleven preceding monthly maxima by calendar month in `opening_hourly_peaks_kw` and identify their meter or billing evidence in `history_source`. The initial eleven peaks and the current maximum determine the first 12-month average. Each subsequent cycle drops the oldest peak and adds its own.

Two checks govern both Small Power entries. First, the twelve monthly maxima must average strictly below 50 kW. Second, if any one of them equals or exceeds 50 kW, PEC may reclassify the account as Large Power. With eleven prior peaks of 6 kW and a current hourly peak of 50 kW, the mean is 9.67 kW. In that case the member’s actual class still requires a PEC decision. The simulator requires an explicit, month-keyed reference in `retained_class_sources` for each billed month whose window includes that peak. An assignment notice covering several affected cycles may be referenced for each. This requirement documents the uncertainty of reclassification and is an implementation evidence rule. The flat schedule has no demand charge.

PEC’s reclassification provision refers to a period of at least twelve months or until the rolling twelve-month average falls below 50 kW. A meter already on Large Power remains outside this adapter until PEC documents its effective return to Small Power. Record both effective dates and the return notice. A return before a year also requires PEC’s documented rolling average below 50 kW. A rate change partway through a calendar meter cycle requires a separate treatment. The dated board materials and October 2026 tariff retain the hourly-demand definition and discretionary language. [December 2024 board tariff action](https://pec.legistar.com/LegislationDetail.aspx?FullText=1&GUID=03CD5BFF-A565-4599-A5B8-4A9347E30329&ID=7060678) · [March 2025 Small Power schedule](https://pec.legistar1.com/pec/attachments/97146444-5f30-463b-b185-3fb8d74d390f.pdf) · [October 2026 schedule](https://mypec.com/wp-content/uploads/tariff/Tariff_and_Business_Rules.pdf#page=71)

## Charges, credits and local amounts

All three entries report separate lines for monthly availability, delivery, flat base power and TCOS. Only an enrolled RFR meter gets the $1 monthly eBilling credit, the $1.50 monthly eDraft bank-payment credit, or both. Each credit is separately identified. PEC's tariff restricts these credits to residential, farm and ranch service. A credit-card autopay enrollment alone does not qualify for eDraft. [Tariff §500.1.2–3](https://mypec.com/wp-content/uploads/tariff/Tariff_and_Business_Rules.pdf#page=46) · [PEC's bill explanation](https://mypec.com/residential-rates/understanding-your-bill/)

The output is a **recurring-charge subtotal**. PEC’s municipal franchise fee depends on the location and franchise. Sales taxes depend on the premises, jurisdiction and applicable exemption. PEC’s October 2025 Cedar Park sample shows $11.44 in franchise fees and $5.95 in tax as charges beyond the recurring lines. The farm and ranch class itself does not establish a tax exemption. The implementation omits these locality-dependent amounts, capital-credit retirements and individual adjustments such as voluntary round-up. The subtotal, exclusions and account evidence accompany the results. [Tariff §§500.1.15–16](https://mypec.com/wp-content/uploads/tariff/Tariff_and_Business_Rules.pdf#page=52) · [Cedar Park sample, page 2](https://mypec.com/wp-content/uploads/2023/11/PEC-FIXED-SAMPLE-BILL-2025-10.pdf#page=2)

See the [rate ledger](PEC_Texas_Rates.md) for each dated component and the [independent benchmarks](PEC_Texas_Benchmarks.md) for the bill arithmetic.
