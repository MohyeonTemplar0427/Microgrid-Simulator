# CenterPoint Houston secondary service greater than 10 kVA

Houston tariff §6.1.1.1.3, Sheet 6.3, covers nonresidential secondary service at one metered delivery point. The ordinary non-IDR calculation uses the highest **15-minute apparent demand in kVA** in the current billing month for both transmission NCP and distribution billing demand. A customer remains in the larger schedule for at least 12 months after a peak above 10 kVA. Customers who exceeded 700 kVA in any preceding billing month, or previously paid 4CP transmission charges, require IDR/4CP treatment. For the grid-only small-business study, the utility classification, recorded peak history and evidenced constant interval power factor establish the demand inputs. Ambit’s separate retail eligibility uses kW. [Houston tariff, sheets 6.2 and 6.3](https://assets.centerpointenergy.com/api/public/content/tariff-for-retail-delivery-service-9-30-2026.pdf#page=86) · [Ambit contracts and eligibility](CenterPoint_Houston_Retail.md)

## Delivery rates and dates

The table gives recurring pretax delivery only. Each monthly amount includes the standard non-IDR customer and metering charges. Energy efficiency is the only nonzero energy charge for this class. Distribution, transmission cost recovery, nuclear decommissioning, rate case expenses, restoration charges, deferred-tax and transition refunds, distribution cost recovery, temporary emergency facilities and the rate reduction credit use demand. Each factor is retained separately. Base transmission and the IRA factor are zero. Confirm the historical rider service territories and fully paid, uncorrected normal bill. Municipal franchise credits and competitive metering require other account treatment. [Controlling tariff and rider tables](https://assets.centerpointenergy.com/api/public/content/tariff-for-retail-delivery-service-9-30-2026.pdf#page=89)

| Complete service month(s) | $/month | $/kWh | $/current peak kVA |
| --- | ---: | ---: | ---: |
| January 2025 | 10.41 | .000538 | 9.846217 |
| March 2025 | 10.41 | .000720 | 9.525382 |
| May–June 2025 | 13.41 | .000720 | 9.363393 |
| July 2025 | 13.41 | .000720 | 9.715955 |
| August 2025 | 13.41 | .000720 | 9.653647 |
| October–November 2025 | 13.41 | .000720 | 10.221638 |
| January 2026 | 13.41 | .000720 | 10.368317 |
| March–April 2026 | 13.41 | .000930 | 10.103698 |
| May 2026 | 13.41 | .000930 | 10.001288 |
| June–July 2026 | 13.41 | .000930 | 10.298260 |
| August 2026 | 13.41 | .000930 | 9.926679 |
| September–October 2026 | 13.41 | .000930 | 10.815771 |

Texas meter-read rules allow the DCRF, TCRF, TEEEF and TC5 revisions to use the documented final-day scheduled read. Five mixed cycles remain blocked. February 2025 crosses the end of the original restoration refund, April 2025 the rate case, September 2025 SRC II, December 2025 the reinstatement and termination of the rate reduction credit, and February 2026 SRC III. The delivery review covers January 2025 through October 2026. November 2026 includes another TC5 change. Later complete-cycle allocation and any further revisions are outside this ledger. The retail contract term and label date further restrict available studies. [Shared chronology, read notices and exceptions](CenterPoint_Houston_Delivery.md) · [Archived signed retail editions](CenterPoint_Houston_Retail.md)

## Independent bill checks

* TXU’s January 30, 2025 Houston column gives $10.41, $0.000538/kWh and $9.846217 per unit of demand. Its April 11, 2026 column gives $13.41, $0.000930/kWh and $10.103698. The utility tariff supplies the Houston kVA unit. [TXU January 2025](https://www.txu.com/-/media/Project/VistraApps/DT/Files/Content-Pages/Help-Center/20250130_-_TDU_Charges_Web_Update_COMMERCIAL_GT10KW_ENG_DETAIL.pdf) · [TXU April 2026](https://www.txu.com/-/media/Project/VistraApps/DT/Files/Content-Pages/Help-Center/20260411_-_TDU_Charges_Web_Update_COMMERCIAL_GT10KW_ENG_DETAIL.pdf)
* On the May 10, 2025 Houston Ambit labels, the delivery example at 2,500 kWh and 11 units of demand is $118.207323. At 3,500 kWh and 16 units it is $165.744288. At 12.90¢/kWh supply, each gives the disclosed 17.6¢ average. At 11.50¢/kWh supply, each gives 16.2¢. The published 1,500 kWh/7-unit illustration uses the smaller delivery class. [Ambit TSC 12](https://mediaserver.ambitenergy.com/Media/Get/TSC1YTCNG12_555_284_1/EN) · [Ambit TSC 24](https://mediaserver.ambitenergy.com/Media/Get/TSC24MTCNG24_557_284_1/EN)
* CenterPoint’s separately filed October and November 2025 PUCT workbooks list $5.922852 per billing kVA plus $4.298786 per NCP kVA. Both use current NCP for an ordinary non-IDR account, giving $10.221638/kVA. The original RRC sheet explicitly ended the credit October 1. The later December 15 revision restored it until the additional refund was exhausted. All three ordinary Houston classes follow these dates. [October 2025 workbook](https://interchange.puc.texas.gov/Documents/58511_8_1540664.ZIP) · [November 2025 workbook](https://interchange.puc.texas.gov/Documents/58511_11_1549034.ZIP) · [Original RRC sheet](https://assets.centerpointenergy.com/api/public/content/tariff-for-retail-delivery-service-9-17-2025.pdf?v=357e8a9c#page=141)
* The March 2026 PUCT workbook gives $6.492438 plus $3.611260 per kVA. The June report gives $6.687000 plus $3.611260. The September 30 DCRF changes the final September read from the September 1 filing, so it matches the October 1 workbook at $6.473180 plus $4.342591. [March report](https://interchange.puc.texas.gov/Documents/58511_34_1590002.ZIP) · [June report](https://interchange.puc.texas.gov/Documents/58511_46_1645923.ZIP) · [October report](https://interchange.puc.texas.gov/Documents/58511_63_1683971.ZIP)

Private source PDFs, extracted tariff text, hashes and dated links are in `.cache/centerpoint_tx/delivery/manifest.json`. PUCT originals and the targeted demand test receipt are in `.cache/ercot_commercial/cnp_demand/`. [Demand factors](../src/billing/centerpoint_tx_demand.py) · [Independent tests](../test/test_centerpoint_tx_demand.py)
