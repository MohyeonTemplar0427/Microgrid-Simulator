# Austin Energy Secondary Voltage 2

The standard inside-city secondary rate covers established private commercial meters assigned to SV2 for the rendered bill year. Austin averages the four monthly metered peak demands from the preceding June through September. The average must be at least 10 kW and below 300 kW. A particular study month can peak below 10 kW or at or above 300 kW while the annual assignment applies. Estimated new-service classes and discretionary reassignments require different evidence. [FY25 tariff, General Service pp. 6–8](https://services.austintexas.gov/edims/document.cfm?id=439046) · [FY26 tariff, pp. 6–8](https://austinenergy.com/-/media/project/websites/shared/pdfs/rates/tariff.pdf?rev=8da59e9d56ce47e5ac850bb88c436a4f) · [FY27 tariff, General Service](https://services.austintexas.gov/edims/document.cfm?id=478632)

Use the highest local 15-minute import kW to calculate the month's demand charge and regulatory charge. The ordinary grid-only account must document a power factor of at least 0.90 at the interval or tied intervals with the greatest kW. If the recorded factor is below 0.90, the tariff divides peak kW × 0.90 by the recorded factor rounded to the nearest hundredth. It illustrates a 13.5 kW peak at 0.867 PF as 14.0 billed kW. This implementation blocks corrected demand because the published illustration does not establish the billing precision for all corrected quantities. Demand-meter PF and representative circuit assumptions have separate sources. [Austin FY26 demand rule](https://austinenergy.com/-/media/project/websites/shared/pdfs/rates/tariff.pdf?rev=8da59e9d56ce47e5ac850bb88c436a4f#page=7)

| Rendered bill dates | Customer $/month | Demand $/kW | Energy $/kWh | Regulatory $/kW | Community benefit $/kWh |
| --- | ---: | ---: | ---: | ---: | ---: |
| January–October 2025 | 57.22 | 9.36 | .01840 | 3.73 | .00742 |
| November 2025–September 2026 | 60.08 | 9.83 | .01932 | 3.73 | .00948 |
| October 1–December 2, 2026 | 63.08 | 10.32 | .02029 | 5.03 | .00856 |

The service-area lighting, assistance and efficiency components of the community benefit charge post separately. The base power supply adjustment and its signed administrative adjustment are charged per kWh. The ordinary fully taxable Austin/Capital Metro account carries 1% city, 1% transit and 6.25% state tax assessed separately on the cent-rounded charges. The modeled service period covers completed regular calendar months from January 2025 through November 2026, plus documented ordinary 30–31-day read cycles. The print date selects the tariff. [Monthly PSA ledger](Austin_Energy_Rates.md) · [Service and tax evidence](Austin_Energy_Base.md)

## Independent bill checks

This benchmark uses 5,000 kWh, a 25 kW peak and peak-interval PF of 0.95. Applying the city's fee sheets independently gives the following ordinary electric bills. The tests reproduce the amounts with a 15-minute load trace. These are calculated benchmarks rather than customer statements.

| Bill month | Taxable subtotal | Total with tax |
| --- | ---: | ---: |
| March 2025 | $730.32 | $790.57 |
| May 2025 | $719.47 | $778.82 |
| November 2025 | $748.98 | $810.77 |
| July 2026 | $738.68 | $799.63 |
| October 2026 | $786.68 | $851.59 |

[March 2025 PSA](https://services.austintexas.gov/edims/document.cfm?id=446003) · [May 2025 fee sheet](https://services.austintexas.gov/edims/document.cfm?id=450527) · [November 2025 fee sheet](https://services.austintexas.gov/edims/document.cfm?id=462099) · [July 2026 fee sheet](https://austinenergy.com/-/media/project/websites/shared/pdfs/rates/coa-utilities-rates-and-fees.pdf?rev=0d2ed0a98fd640bda2e9e05390fd9034) · [October 2026 fee sheet](https://services.austintexas.gov/edims/document.cfm?id=482768)

On engine `1ca814f1cbf1781ea481fc1f7bb61459e461c857b395f1787c966faa1e25bf87`, the hypothetical grid-only SV2 study totaled **$14,704.84 for 2025** and **$13,729.18 for January–November 2026**. The independent Decimal audit recomputed metered energy and peak from 67,104 exported quarter-hours, and matched all 276 component lines across the 23 monthly bills. The annual case passed 35,040 representative OpenDSS interval checks and the 2026 case passed 32,064. [2025 matrix](../.cache/ercot_commercial/austin25/validation.json) · [2026 matrix](../.cache/ercot_commercial/austin26/validation.json) · [Independent source and bill receipt](../.cache/austin_sv2/independent.json)
