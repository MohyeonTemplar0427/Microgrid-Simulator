# CenterPoint Energy Houston Electric delivery

CenterPoint's retail delivery tariff bills the retail electric provider. Each scenario requires a Houston-specific retail contract in addition to the delivery classification. This ledger covers ordinary metered service on the Houston system from January 2025 through October 2026. The individually dated utility books and the November 13, 2026 TC5 revision bound the review. [Houston tariff archive](https://www.centerpointenergy.com/en-us/our-services/rates-tariffs/historical) · [Active Houston tariffs](https://www.centerpointenergy.com/en-us/our-services/rates-tariffs/houston-electric)

## Eligibility and meter dates

- **Residential Service, §6.1.1.1.1, sheet 6.1.** One standard single-phase meter at one point of delivery serving a private dwelling exclusively for residential use. The schedule addresses mixed-use reclassification and multiple dwellings. The implementation covers independently metered ordinary dwellings. [Sheet 6.1, pp. 83–85](https://assets.centerpointenergy.com/api/public/content/tariff-for-retail-delivery-service-9-30-2026.pdf#page=83)
- **Secondary Service Less Than or Equal to 10 kVA, §6.1.1.1.2, sheet 6.2.** Ordinary nonresidential use at secondary distribution voltage, one point of delivery, one meter, no sharing or resale. The highest 15-minute apparent demand in the current month and the peak in **each of the preceding eleven months** must be ≤10 kVA. Exactly 10 qualifies. Exceeding 10 moves the customer to the larger secondary schedule for at least twelve months. Apply the documented meter classification and apparent-demand evidence. An 8 kW load at 0.75 power factor draws 10.67 kVA. [Sheet 6.2, pp. 86–88](https://assets.centerpointenergy.com/api/public/content/tariff-for-retail-delivery-service-9-30-2026.pdf#page=86)
- **Full monthly charge.** §6.2.3(1) calls for 30-day proration outside the company's normal billing period. A normal period typically spans 27–35 days between consecutive scheduled meter reads. This implementation requires a complete calendar month confirmed as one normal cycle, with the scheduled end read and delivery invoice on its final day. The separately documented retail bill date can differ. [Sheet 6.23](https://assets.centerpointenergy.com/api/public/content/tariff-for-retail-delivery-service-9-30-2026.pdf#page=234)
- **Historical rider eligibility.** The modeled ordinary account receives all applicable riders and credits in its filed class. The original SRC/ADFIT refund relates to the August 26, 2009 certificated service area, and the TC5 refund relates to the May 1, 1999 HL&P service area. SRC II and SRC III attach to the June 5, 2025 and October 23, 2025 service areas. These are premises and tariff classifications. ADFIT II and III apply partial-payment rules for the customer or REP. Full credit assumes normal, fully paid, uncorrected service on both sides. Certain on-site generation is subject to additional restoration charges on self-consumed output. The ordinary import calculation requires evidence of import-only rider treatment. Municipal accounts that qualify for franchise credits, unmetered, shared, resale, special facilities, class transitions, adjustments and nonstandard metering fall outside the ordinary calculation. [Original SRC and TC5, sheets 6.7.4 and 6.7.5](https://assets.centerpointenergy.com/api/public/content/tariff-for-retail-delivery-service-9-8-24.pdf?v=ad5ba825#page=171) · [SRC II and III](https://assets.centerpointenergy.com/api/public/content/tariff-for-retail-delivery-service-3-1-2026.pdf?v=fac04b20#page=112)

## Recurring components and billable periods

Each schedule has separate monthly customer and meter charges. Before April 28, 2025 the residential monthly charges were $2.30 and $2.09, and the small secondary charges were $2.26 and $2.32. Since the April 28 revision they are $2.11 and $2.79 residential, and $2.01 and $2.95 small secondary. The base transmission system charge is $0.00. The table gives the sums of the filed per-kWh components on the supported final-day read. The billing module keeps each charge and credit separately.

| Complete service month(s) | Residential $/kWh | Secondary ≤10 kVA $/kWh |
| --- | ---: | ---: |
| January 2025 | .053509 | .037296 |
| March 2025 | .043380 | .036958 |
| May–June 2025 | .042392 | .035603 |
| July 2025 | .044608 | .037601 |
| August 2025 | .044393 | .037267 |
| October–November 2025 | .059027 | .037579 |
| January 2026 | .060009 | .038493 |
| March–April 2026 | .049993 | .038982 |
| May 2026 | .049715 | .038653 |
| June–July 2026 | .051461 | .040249 |
| August 2026 | .049811 | .039224 |
| September–October 2026 | .065333 | .042983 |

The billing factors cover base distribution, nuclear decommissioning (NDC), transmission and distribution cost recovery (TCRF, DCRF), energy efficiency (EECRF), temporary emergency facilities (TEEEF), rate-case expenses (RCE), rate reduction credit (RRC), the original SRC/ADFIT and TC5 refunds, both later restoration charges (SRC II/III), and the corresponding ADFIT II/III credits. The earlier TC, original ADFIT, COVID relief and EECRF remand factors were zero for these classes. The later IRA factor applies to both classes at zero dollars per kWh. A zero on an identified schedule means a filed zero or a rider outside its effective period. A missing period raises an error. [September 2024, sheet 6.14.10, September effective column](https://assets.centerpointenergy.com/api/public/content/tariff-for-retail-delivery-service-9-8-24.pdf?v=ad5ba825#page=232) · [April 2025 revised base and riders](https://assets.centerpointenergy.com/api/public/content/tariff-for-retail-delivery-service-4-28-25-tariff-for-retail-delivery-service-4-28-25?v=281eacf2) · [October 2026 controlling book](https://assets.centerpointenergy.com/api/public/content/tariff-for-retail-delivery-service-9-30-2026.pdf)

TCRF, DCRF and TEEEF explicitly apply by scheduled meter-read date. This gives the July 21, 2025 DCRF, August 15, 2026 TEEEF and September 30, 2026 DCRF to the full cycles with a confirmed final-day scheduled read. The final TC5 retailer notice gives the same rule for reads on and after May 18, 2026. The original notice URL is available in the indexed official PDF but returned HTTP 404 on direct retrieval following the website migration. The May book confirms the factor and effective date. [July 2025 DCRF, sheet 6.14.10](https://assets.centerpointenergy.com/api/public/content/tariff-for-retail-delivery-service-7-21-2025-tariff-for-retail-delivery-service-7-21-2025.pdf?v=7b2e297c#page=126) · [May 18 TC5 notice, PUCT 59113](https://www.centerpointenergy.com/en-us/Services/2026%20Market%20Notices/CNP%20Implementation%20of%20TC5%20Refund%20Effective%20May%2018%2C%202026%20-%20Update.pdf) · [TC5 rate sheet](https://assets.centerpointenergy.com/api/public/content/tariff-for-retail-delivery-service-5-18-2026.pdf?v=e08b0dad#page=157)

**Five full calendar cycles are blocked.** The tariff gives the changed factor or base charge but the reviewed evidence did not resolve allocation across the mid-cycle boundary for these components.

| Month | Unresolved crossing |
| --- | --- |
| February 2025 | February 26 end of the original SRC/ADFIT refund |
| April 2025 | April 28 change to both monthly charges, base distribution, NDC and RCE |
| September 2025 | September 17 introduction of SRC II and ADFIT II |
| December 2025 | The original RRC expired October 1. The December 15 revision restored the credit with a new refund obligation and the December 30 revision set its factors to zero. |
| February 2026 | February 26 introduction of SRC III and ADFIT III |

The April 28 rate-case reminder (PUCT 56211), September 17 SRC II notice (57559), December 26 RRC status update (57827) and February 20 SRC III notice (58252) identify dates or changes to the refund obligation. None of the reviewed notices resolved the relevant mixed-cycle determinants. The legacy February 2025 book confirms the zero refund factor. The delivery ledger supports 17 of the 22 reviewed complete months. Each retail product may cover fewer cycles. [February 2025 refund revision](https://assets.centerpointenergy.com/api/public/content/tariff-for-retail-delivery-service-2-26-25.pdf?v=bdbde32a#page=227) · [September 2025 financing sheets](https://assets.centerpointenergy.com/api/public/content/tariff-for-retail-delivery-service-9-17-2025.pdf?v=357e8a9c#page=119) · [December 30 RRC revision](https://assets.centerpointenergy.com/api/public/content/houston-electric-tariff-for-retail-delivery-service-dec-2025.pdf?v=6fc96006#page=141) · [February 2026 financing sheet in March archive](https://assets.centerpointenergy.com/api/public/content/tariff-for-retail-delivery-service-3-1-2026.pdf?v=fac04b20#page=135)

## Source and development receipts

The [rate module](../src/billing/centerpoint_tx_delivery.py) links each cycle to its controlling archived book. Review copies of 17 archived editions and the November 13, 2026 active edition are in the ignored directory `.cache/centerpoint_tx/delivery/`. `manifest.json` records issuer URLs, PDF hashes and the retrieved editions. The May 2026 TC5 clock has a separate indexed-source receipt. Decimal tests cover both classes, the September 2024 effective DCRF column carried into 2025, the two fixed charges, rider-specific reads, restoration charges and credits, incomplete periods, and unknown schedules. [Delivery tests](../test/test_centerpoint_tx_delivery.py)
