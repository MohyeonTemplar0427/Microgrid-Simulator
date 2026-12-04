# Pedernales Electric Cooperative grid-only billing benchmarks

## Three-phase Small Power benchmark

At 1,250 kWh per month, the February 2025 three-phase subtotal under the common Small Power schedule is $167.66. March 2025 produces $197.57, with $57.50 for availability, $33.13 for delivery, $77.38 for flat power and $29.56 for TCOS. The next March base-power increase changes the February 2026 subtotal of $192.92 to $197.92 in March 2026. These estimates use per-line rounding and exclude local fees and taxes. A member's 50 kW classification record must also qualify. [PEC board phase split](https://pec.legistar1.com/pec/attachments/1cc633bd-f5a4-4ca4-bb42-1b6509e0cdc9.pdf#page=8) · [March 2026 three-phase tariff p. 72](https://pec.legistar1.com/pec/attachments/91c0ed3d-31e1-4170-a212-0211ac19993f.pdf#page=72)

## Constant-use comparison across rate changes

The comparison uses one meter, 1,250 kWh of delivered electricity in a complete calendar month, and per-component rounding to the nearest cent with half cents rounded up. The residential account takes paper bills and pays without bank draft. The commercial account holds the single-phase Small Power assignment. Each subtotal includes service availability, delivery, flat base power and transmission cost of service (TCOS). Taxes, franchise fees, capital credit distributions and account-specific adjustments are outside these subtotals.

| Service period | Residential service / delivery | Small Power service / delivery | Flat base power | TCOS | Residential subtotal | Small Power subtotal |
|---|---:|---:|---:|---:|---:|---:|
| Jan–Feb 2025 | $22.50 / $35.51 | $37.50 / $27.47 | $73.13 | $29.56 | $160.70 | $167.66 |
| Mar–May 2025 | $32.50 / $28.18 | $37.50 / $9.81 | $77.38 | $29.56 | $167.62 | $154.25 |
| Jun–Sep 2025 | $32.50 / $28.18 | $37.50 / $9.81 | $77.38 | $17.39 | $155.45 | $142.08 |
| Oct 2025–Feb 2026 | $32.50 / $28.18 | $37.50 / $9.81 | $77.38 | $24.91 | $162.97 | $149.60 |
| Mar–May 2026 | $32.50 / $28.18 | $37.50 / $9.81 | $82.38 | $24.91 | $167.97 | $154.60 |
| Jun–Sep 2026 | $32.50 / $28.18 | $37.50 / $9.81 | $82.38 | $17.38 | $160.44 | $147.07 |
| Oct–Nov 2026 | $32.50 / $28.18 | $37.50 / $9.81 | $82.38 | $25.86 | $168.92 | $155.55 |

The March 2025 change increases the residential subtotal by $6.92 at this usage. PEC's advance estimate of $6.93 follows from rounding the combined unrounded difference of $6.92625. Single-phase Small Power drops by $13.41 because its delivery charge falls from $0.021977 to $0.007849 per kWh. Its $37.50 meter charge stays the same. The March 2026 change adds $5 to both accounts through the flat base power charge, which increases by $0.004000 per kWh. [2025 rate-plan comparison, p. 19](https://mypec.com/wp-content/uploads/2024/01/2025-Rate-Plan.pdf#page=19) · [Residential delivery amendment](https://pec.legistar1.com/pec/attachments/d89e9c15-7bb2-435b-b112-7e42a0c1cbe5.pdf) · [Small Power amendment, p. 1](https://pec.legistar1.com/pec/attachments/97146444-5f30-463b-b185-3fb8d74d390f.pdf) · [Flat base amendment](https://pec.legistar1.com/pec/attachments/a7bc6738-715e-4c64-a4a7-6bd1747d45d8.pdf) · [2026 adopted tariff](https://pec.legistar1.com/pec/attachments/91c0ed3d-31e1-4170-a212-0211ac19993f.pdf)

PEC's July 12, 2026 residential rate table gives a summer TCOS of $0.013900/kWh. The common per-kWh TCOS provision allows changes on June 1 and October 1. The October 1, 2026 tariff prints $0.020688/kWh for both classes. [Archived PEC summer 2026 rate table](https://web.archive.org/web/20260712144050id_/https://mypec.com/residential-rates/) · [PEC October tariff, §500.1.8.1](https://mypec.com/wp-content/uploads/tariff/Tariff_and_Business_Rules.pdf#page=49)

## Published PEC residential bills

Each example includes one meter-read cycle crossing a TCOS change. PEC splits the kWh by service date and rounds the two TCOS lines separately. The samples show both current tariff charges and a separately calculated budget payment. They provide arithmetic and effective-date checks for the simulator's calendar-month studies.

| PEC bill | Delivered kWh | Fixed / delivery / base power as printed | TCOS before / after change | Additional lines | Current charges | Budget due |
|---|---:|---|---|---|---:|---:|
| June 2025, Kyle | 1,380 | $32.50 / $31.12 / $85.43 | 1,240 × $0.023644 = $29.32 / 140 × $0.013909 = $1.95 | −$1 paperless, −$1.50 draft, $8 franchise, $2.79 tax | $188.61 | $164.00 |
| October 2025, Cedar Park | 2,583 | $32.50 / $58.24 / $159.89 | 2,501 × $0.013909 = $34.79 / 82 × $0.019930 = $1.63 | −$1 paperless, $11.44 franchise, $5.95 tax | $303.44 | $281.00 |
| October 2025, variable budget | 1,552 | $32.50 / $34.99 / $96.07 | 1,505 × $0.013909 = $20.93 / 47 × $0.019930 = $0.94 | −$1 paperless, −$1.50 draft, $0.07 voluntary round-up | $183.00 | $224.00 |

Both October examples reproduce to the cent using the printed kWh and rates. In the June example, 1,380 × $0.022546 gives $31.11 and 1,380 × $0.061900 gives $85.42 after rounding. Each printed charge is one cent higher. The printed lines sum to $188.61, while a calculation using the displayed quantities gives $188.59. The source leaves the two-cent difference unexplained. [PEC June bill, p. 2](https://mypec.com/wp-content/uploads/2023/11/2025-06-Bill-Sample-Variable-Budget-Bill.pdf#page=2) · [PEC October fixed-budget bill, p. 2](https://mypec.com/wp-content/uploads/2023/11/PEC-FIXED-SAMPLE-BILL-2025-10.pdf#page=2) · [PEC October variable-budget bill, p. 2](https://mypec.com/wp-content/uploads/2023/11/2025-10-Budget-Bill-Variable.pdf#page=2)

Sections 500.1.2–3 limit the $1 paperless and $1.50 bank-draft credits to Residential, Farm and Ranch meters. The sums in the examples include the particular member's other charges. Municipal boundaries and local ordinances determine franchise fees. The PEC board decides capital credit distributions based on member history and the cooperative's financial position. These records supply no single franchise, sales-tax or capital-credit amount for a generic PEC member. [Tariff §§500.1.2–3](https://mypec.com/wp-content/uploads/tariff/Tariff_and_Business_Rules.pdf#page=46) · [Tariff §500.1.15](https://mypec.com/wp-content/uploads/tariff/Tariff_and_Business_Rules.pdf#page=52) · [PEC capital credits](https://mypec.com/capital-credits/)

## Small Power assignment

Section 500.3.1 requires a commercial service location with a rolling 12-month average of its monthly maximum hourly demands below 50 kW. For example, eleven 40 kW maxima and one 50 kW maximum average 40.83 kW. This meets the average test, but the 50 kW month gives PEC discretion to move the account to Large Power. The tariff describes a reclassification for at least 12 months or until the rolling average drops below 50 kW. A confirmed assignment matters independently of eligibility arithmetic. An average of exactly 50 kW fails the Small Power test. [PEC Small Power schedule, §500.3.1](https://pec.legistar1.com/pec/attachments/97146444-5f30-463b-b185-3fb8d74d390f.pdf#page=1)

## Independent rebill of saved studies

The Decimal audit used the published rates above and the frozen studies' quarter-hour import CSVs. It matched each billing component before and after rounding, checked the recurring subtotals in both JSON and CSV, and followed the commercial meter's hourly maxima and rolling 11-month history through each cycle. It also verified that each saved electrical replay row matched the scheduled grid-only import and that every local calendar cycle had its expected quarter-hours across daylight-saving transitions.

| Study period | Residential subtotal | Single-phase Small Power subtotal | Monthly bills | Component lines | Replayed intervals, both meters |
|---|---:|---:|---:|---:|---:|
| Full 2025 | $1,818.42 | $2,629.68 | 24 | 120 | 70,080 |
| Jan–Nov 2026 | $1,699.80 | $2,401.85 | 22 | 110 | 64,128 |

The four studies use the historical validation driver's hypothetical account and load profiles. The two residential studies specify paper billing and no bank draft. Totals apply to engine `ad6c662ab2af831b379a3e912a505a25efacdce4fc5b71b21ffeccf8e4301602`. The private receipt `.cache/pec_tx/independent/rebill-receipt.json` records source and artifact hashes, study IDs, monthly subtotals, interval counts and the external bill discrepancies.
