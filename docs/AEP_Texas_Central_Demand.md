# AEP Texas Central commercial secondary demand delivery

AEP Texas §6.1.1.1.3 covers nonresidential secondary voltage above 10 kW at one point of delivery measured by one meter. This implementation prices original Central territory, the standard company meter, ordinary service, NCP transmission and the Commercial and Small Industrial – Demand TC-3 class. Former Oncor McAllen/Mission and North premises have different riders. The TC-3 class requires a demand meter and annual maximum measured demand below 12,500 kVA. Confirm those assignments from the account. The tariff specifies single-phase service and allows three-phase service with qualifying motors or AEP approval. An account formerly assigned to 4CP or with a previous monthly peak of at least 700 kW requires separate treatment. [AEP tariff pp. 119–121](https://www.aeptexas.com/lib/docs/ratesandtariffs/Texas/AEP_TEXAS_TARIFF_Eff_Nov_6-2026-TC3.pdf#page=119) · [TC-3 class definitions pp. 146–147](https://www.aeptexas.com/lib/docs/ratesandtariffs/Texas/AEP_TEXAS_TARIFF_Eff_Nov_6-2026-TC3.pdf#page=146)

The current maximum 15-minute kW sets base distribution, NCP transmission, DCRF, RAR and mobile facilities charges. Section 6.1.1.1.3 applies an 80% ratchet to TC-3, NDC, SRC and ADFIT. These four use the higher of current demand and 80% of the highest measured NCP over the preceding eleven months. A prior peak of 30 kW and a current peak of 18 kW produce 24 kW on those four lines. Monthly billed kWh, current kW and prior actual kW are distinct quantities. Special equipment, estimated demand, competitive-meter credits, power-factor or operational adjustments require additional account evidence.

## Effective delivery rates

The dates below refer to original cycle-31 delivery invoices. The assigned billing month must match the modeled full service month and the delivery invoice must be dated its final day. The fixed lines are $2.28 customer and $19.72 meter per month. ITR is a single percentage of the sum of the fixed lines and base distribution at $7.148 per actual kW. [Dates, cycle calendar, blocked months and official filings](AEP_Texas_Central_Delivery.md)

| Charge and unit | Effective values during the supported cycles |
| --- | --- |
| Base distribution, $/actual kW | 7.148 throughout |
| TCRF, $/actual kW | Jan 2025 4.587271, Mar 1 4.314666, Sep 1 4.375157, Mar 20 2026 4.148935, Sep 29 4.139791 |
| DCRF, $/actual kW | Jan 30 2025 .229231, Aug 4 .550016, Mar 20 2026 .859422, Sep 29 .735577 |
| Mobile facilities, $/actual kW | Jan 2025 .22171, Sep 1 .22810, Sep 1 2026 .17253 |
| RAR, $/actual kW | Jan 2025 .052535, Jul 22 zero. A one-billing-month 2026 adjustment remains blocked. |
| EECRF, $/kWh | Jan 2025 .000902, Mar 1 .000670, Mar 1 2026 .000743 |
| RCE, $/kWh | Jan 2025 .0000633, Sep 22 zero |
| TC-3, $/ratcheted kW | Zero in 2025. Feb–Mar 2026 −.574924. Apr 30 onward zero. |
| NDC, $/ratcheted kW | .046998 in the assigned June billing month each year, zero otherwise |
| SRC, $/ratcheted kW | Jan 2025 .225180, May 30 .348575, Aug 28 .265218, Apr 30 2026 .422174, Aug 28 .347697 |
| ADFIT, $/ratcheted kW | Jan 2025 −.012576, Aug 28 −.013764, Aug 28 2026 −.016619 |
| ITR, fraction of base-rate revenue | Jan 2025 −.008135, Sep 19 zero. The one-billing-month 2026 reconciliation remains blocked. |

Delivery coverage spans January–December 2025, February–June 2026 and September–November 2026. January 2026, July–August 2026 and December 2026 remain blocked as in the original Central ledger. The project 58511 utility workbooks independently show the one-month RAR of +$.048568/kW and ITR of −.001362, then zeroes. They supply no cycle-31 invoice allocation. The earlier workbook also carries obsolete RCE and ITR entries after AEP's reported September 2025 cessation. Docket 59398 records those cessation dates. A retail plan's effective dates and eligibility may further restrict a complete bill. [August monthly report](https://interchange.puc.texas.gov/search/documents/?controlNumber=58511&itemNumber=54) · [September report](https://interchange.puc.texas.gov/search/documents/?controlNumber=58511&itemNumber=60) · [PUCT cessation order](https://interchange.puc.texas.gov/Documents/59398_16_1664198.PDF)

## Independent reconciliations

- The Ambit May 10, 2025 demand illustration used $21.82 fixed, $.000733/kWh and $12.121062/kW before the May 30 SRC change. The tariff gives $21.821030, $.0007333/kWh and $12.120597020/kW when actual and ratcheted kW match. The $0.00046498/kW difference corresponds to displaying RAR as $.053000 in the REP summaries instead of the filed $.052535 and rounding the base-demand ITR to six decimals. It does not change the rounded average-price examples. [March tariff, RAR sheet p. 190](https://web.archive.org/web/20250401172051id_/https://www.aeptexas.com/lib/docs/ratesandtariffs/Texas/AEP_TEXAS_TARIFF_Effective_March-1-2025.pdf#page=190) · [TXU itemized June report](https://www.txu.com/-/media/Project/VistraApps/DT/Files/Content-Pages/Help-Center/20250629_-_TDU_Charges_Web_Update_COMMERCIAL_GT10KW_ENG_DETAIL.pdf)
- TXU's June 29 composite of $12.244457/kW uses that rounded RAR and shows zero NDC. Replacing the rounded components and applying the filed assigned-June NDC gives $12.290990020/kW when the two demand quantities match. At 4,000 kWh, 18 current kW and 24 ratcheted kW, the delivery subtotal before rounding is **$248.290032360**. [NDC schedule p. 163](https://www.aeptexas.com/lib/docs/ratesandtariffs/Texas/AEP_TEXAS_TARIFF_Eff_Nov_6-2026-TC3.pdf#page=163)
- The independently published December 2025 and April 30, 2026 totals exactly reproduce $12.552727 and $12.792867/kW with equal determinants, plus $22/month and $.000670 or $.000743/kWh. Using the same 4,000 kWh and 18/24 kW case gives **$252.137810** and **$257.694066**. The February 2026 TC-3 refund takes the corresponding February subtotal to **$238.339634**. These are delivery amounts before supply, retail fees or tax. [TXU December report](https://www.txu.com/-/media/Project/VistraApps/DT/Files/Content-Pages/Help-Center/20251207_-_TDU_Charges_Web_Update_COMMERCIAL_GT10KW_ENG_DETAIL.pdf) · [TXU April report](https://www.txu.com/-/media/Project/VistraApps/DT/Files/Content-Pages/Help-Center/20260430_-_TDU_Charges_Web_Update_COMMERCIAL_GT10KW_ENG_DETAIL.pdf) · [AEP TC-3 closure](https://interchange.puc.texas.gov/Documents/58549_17_1688743.PDF)
