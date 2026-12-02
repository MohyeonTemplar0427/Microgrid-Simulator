# CPS Energy monthly electric adjustments

CPS publishes a system fuel adjustment and a combined fuel and regulatory adjustment for each retail class. The residential tariff RE uses the **RES** column. General Service uses **PL**. The ledger stores the three published columns in dollars per imported kWh and subtracts the system fuel factor from the selected combined factor to itemize the regulatory charge. This reproduces the total in the corresponding class column. CPS's December 2026 detail sheet independently illustrates that calculation. [CPS billing explanation](https://www.cpsenergy.com/en/about-us/who-we-are/financial-information/fuel-charges.html) · [December 2026 detail sheet](https://www.cpsenergy.com/content/dam/corporate/en/Documents/Finance/20261130Fuel_GasAdj_13mos_ada.pdf)

The rate month is the **CPS billing-cycle month**. San Antonio identifies the beginning of each CPS billing-cycle month as the time the utility sets the fuel adjustment. For historical studies, obtain the designated month from the account. A payment due date, a new financial release date, or a wholesale settlement interval cannot establish the assigned month. A cycle spanning two competing assignments requires additional billing evidence. [City of San Antonio official statement, CPS fuel cost recovery](https://www.sanantonio.gov/Portals/0/Files/Finance/off-statements/2014%20Statement.pdf#page=117)

## Verified chronology

The December 2, 2026 review covers all 23 completed billing months from January 2025 through November 2026. All 23 monthly rows matched across at least two distinct CPS publications. The published December 2026 factors are available for comparison with the earlier sheets. December 2026 was still in progress at review and is excluded from the implemented historical scope. [January 2026 rolling table, archived CPS PDF](https://web.archive.org/web/20260105074921id_/https://www.cpsenergy.com/content/dam/corporate/en/Documents/Finance/20251222-FuelGasAdj-13mos-ADA-1226.pdf) · [December 2026 rolling table](https://www.cpsenergy.com/content/dam/corporate/en/Documents/Finance/RetailFueAdjustmentFactors_Dec2026_ada.pdf)

| CPS billing month | Electric fuel | RE regulatory | PL regulatory |
| --- | ---: | ---: | ---: |
| January 2025 | 0.00698 | 0.01293 | 0.01012 |
| February 2025 | 0.02412 | 0.01426 | 0.01076 |
| March 2025 | 0.02153 | 0.01426 | 0.01076 |
| April 2025 | 0.02695 | 0.01426 | 0.01076 |
| May 2025 | 0.02526 | 0.01426 | 0.01076 |
| June 2025 | 0.02240 | 0.01426 | 0.01076 |
| July 2025 | 0.02752 | 0.01426 | 0.01076 |
| August 2025 | 0.02064 | 0.01426 | 0.01076 |
| September 2025 | 0.02086 | 0.01426 | 0.01076 |
| October 2025 | 0.02782 | 0.01426 | 0.01076 |
| November 2025 | 0.01752 | 0.01686 | 0.01257 |
| December 2025 | 0.02773 | 0.01686 | 0.01257 |
| January 2026 | 0.02127 | 0.01686 | 0.01257 |
| February 2026 | 0.04265 | 0.01576 | 0.01213 |
| March 2026 | 0.03232 | 0.01576 | 0.01213 |
| April 2026 | 0.03077 | 0.01576 | 0.01213 |
| May 2026 | 0.02301 | 0.01576 | 0.01213 |
| June 2026 | 0.01587 | 0.01576 | 0.01213 |
| July 2026 | 0.02401 | 0.01576 | 0.01213 |
| August 2026 | 0.02527 | 0.01576 | 0.01213 |
| September 2026 | 0.02569 | 0.01576 | 0.01213 |
| October 2026 | 0.03023 | 0.01576 | 0.01213 |
| November 2026 | 0.02731 | 0.01576 | 0.01213 |

For 1,000 imported kWh assigned to June 2025, the published charges add $22.40 for fuel and $14.26 for residential regulatory recovery, or $36.66 combined. The same 1,000 kWh under PL adds $22.40 and $10.76, or $33.16. CPS's July 2025 quarterly update independently reconciles residential regulatory recovery as $0.01340/kWh for transmission plus $0.00086/kWh for ERCOT/ERO. The monthly electric fuel factor already includes the STEP surcharge and Winter Storm Uri recovery. CPS has also accounted for the $0.01416/kWh of fuel included in the base rate when it computes the adjustment. [July 2025 historical rate table](https://web.archive.org/web/20250804010508id_/https://www.cpsenergy.com/content/dam/corporate/en/Documents/Finance/20250624_Fuel_Adjustments13%20mos_ada_063025.pdf) · [CPS July 2025 financial update, government-imposed fees](https://www.cpsenergy.com/content/dam/corporate/en/Documents/Finance/CPS%20Appendix%20A%20%2807.31.25%29vF.pdf#page=22) · [CPS adjustment components](https://www.cpsenergy.com/en/about-us/who-we-are/financial-information/fuel-charges.html)

## Source receipts

The [rate module](../src/billing/cps_energy_rates.py) returns the applicable publisher PDF URL and SHA-256 with each rate pair. The historical January 2026 file was recovered from the CPS link on its [January 5, 2026 billing page](https://web.archive.org/web/20260105023936/https://www.cpsenergy.com/en/about-us/who-we-are/financial-information/fuel-charges.html). The [private source manifest](../.cache/cps_energy/rates/source-manifest.json) records the original bytes for six PDFs. It includes 59 in-scope monthly rows from five rolling tables examined against the ledger, and the sixth PDF is a separate breakdown. The [focused tests](../test/test_cps_energy_rates.py) check monthly sums, effective-date boundaries and rejection of unsupported classes and months. [March 2026 rolling table](https://www.cpsenergy.com/content/dam/corporate/en/Documents/Finance/20260224Fuel-adj-13%20mos-ada-22726.pdf) · [November 2026 rolling table](https://www.cpsenergy.com/content/dam/corporate/en/Documents/Finance/RetailFuelAdjustmentFactors_13months_ada.pdf)
