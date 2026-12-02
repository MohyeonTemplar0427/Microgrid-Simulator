# CoServ Electric flat-rate chronology

Reviewed December 2, 2026 for Denton County Electric Cooperative, Inc., doing business as CoServ Electric. The grid-only implementation uses Standard Residential (§202.1) and single-meter Commercial (§202.4) for accounts with maximum demand below 35 kW. Both use bundled retail rates and charge for delivered kWh. CoServ sets the retail rate. ERCOT market prices do not enter either calculation.

## Base charges by service date

| Service dates | Residential customer $/meter-month | Residential energy $/kWh | Commercial customer $/meter-month | Commercial energy $/kWh |
| --- | ---: | ---: | ---: | ---: |
| January 1–October 31, 2025 | 10.00 | 0.127400 | 25.00 | 0.136943 |
| November 1, 2025–November 30, 2026 | 15.00 | 0.123281 | 30.00 | 0.133524 |
| From December 1, 2026, within the reviewed year | 20.00 | 0.123281 | 40.00 | 0.133524 |

The first change raised the meter charge and lowered the volumetric base charge on both schedules. The December 2026 change raised only the meter charge for these accounts. Under §105, a tariff change generally applies to service rendered from its effective date. The simulator can resolve the enacted December base charges separately. December 2026 adjustment factors and a completed December service month were unavailable at the review date. [2025 notice and side-by-side rates](https://www.coserv.com/2025notice/) · [December 2026 notice](https://www.coserv.com/about/tariffs-and-filings/2026-electric-notice/) · [CoServ electric tariff](https://www.coserv.com/about/tariffs-and-filings/)

## Monthly adjustments

The Power Cost Recovery Factor (PCRF) is a signed retail adjustment under §203.1. The Securitized Charges Recovery Factor (SCRF) under §203.2 repays costs financed after Winter Storm Uri. The table covers meters subject to that charge. CoServ’s member bulletin for January 2026 records its annual review and the reduction from $0.0049 to $0.0045 per kWh. The monthly publications label factors by **billing month**. For example, the October 2026 bulletin describes September consumption and then specifies October billing at the new factor. Use the account’s confirmed billing month when it differs from its service dates. [CoServ’s adjustment definitions](https://www.coserv.com/help/how-is-my-electric-rate-calculated/) · [SCRF and financing order](https://www.coserv.com/about/tariffs-and-filings/securitization/) · [October billing bulletin](https://www.coserv.com/what-to-expect-on-your-october-bill/)

| Billing month | 2025 PCRF $/kWh | 2025 SCRF $/kWh | 2026 PCRF $/kWh | 2026 SCRF $/kWh |
| --- | ---: | ---: | ---: | ---: |
| January | −0.010 | 0.0049 | −0.015 | 0.0045 |
| February | −0.010 | 0.0049 | −0.015 | 0.0045 |
| March | −0.010 | 0.0049 | −0.015 | 0.0045 |
| April | −0.005 | 0.0049 | −0.008 | 0.0045 |
| May | −0.005 | 0.0049 | −0.006 | 0.0045 |
| June | −0.005 | 0.0049 | −0.006 | 0.0045 |
| July | −0.008 | 0.0049 | −0.005 | 0.0045 |
| August | −0.010 | 0.0049 | −0.005 | 0.0045 |
| September | −0.010 | 0.0049 | −0.010 | 0.0045 |
| October | −0.010 | 0.0049 | −0.013 | 0.0045 |
| November | −0.015 | 0.0049 | −0.013 | 0.0045 |
| December | −0.015 | 0.0049 | Unverified | Unverified |

For May 2025, the member bulletin labels its PCRF sentence “April billing.” A separate May publication explicitly itemizes the May delivered-energy rate as $0.127400 base, −$0.005000 PCRF and +$0.004900 SCRF, for $0.127300/kWh. CoServ identifies this delivered-energy charge as equal to the Standard Residential charge. The two uniform adjustments also apply to Commercial. The publication’s separate export credit falls outside both plans. [May 2025 delivered-energy table](https://web.archive.org/web/20250520123413if_/https://www.coserv.com/help/how-is-dg-with-buyback-bill-calculated/)

Both the Spanish residential and commercial May 2026 tables show April and May factors at full precision. April residential energy was $0.119781/kWh after the adjustments. A rounded consumer-facing rate or comparison chart alone cannot establish the underlying factors. [Residential table](https://web.archive.org/web/20260514030013if_/https://www.coserv.com/es/servicio/residencial/tarifas-residenciales/) · [Commercial table](https://web.archive.org/web/20260514014535if_/https://www.coserv.com/es/servicio/comercial/tarifas-comerciales/)

## Primary-source ledger

All links below point to CoServ publications or archived captures of them. The SHA-256 digest identifies the exact downloaded file, including any archived content encoding. The private source directory is `.cache/coserv_tx/rates/`. Its `sources.json` maps these URLs to the downloaded files and byte counts. A capture’s contents identify the billing months. Its retrieval date alone does not establish the rate.

| Publication | SHA-256 |
| --- | --- |
| [2025 base notice](https://www.coserv.com/2025notice/) | `393c5c75b4b0584ce7695073788af53201c6791662d1bcdff00cceb8516e8d15` |
| [2026 base notice](https://www.coserv.com/about/tariffs-and-filings/2026-electric-notice/) | `6ff4fa9a181d48072a30353b0ffd2e30635a8c27810fd54c53e307033bb45ddc` |
| [Jan–Feb 2025 residential rows](https://web.archive.org/web/20250214110922id_/https://www.coserv.com/service/residential/residential-rates/) | `1cc60b92f26bacc21b01c11681f776d058c32ff4d88667c38d61a8668f19964a` |
| [March 2025 member bulletin](https://web.archive.org/web/20250418195702if_/https://www.coserv.com/what-to-expect-on-your-march-bill-2/) | `c213e6f774582227c969c8e71de97fd45429956128667267d1a1c3dae3023635` |
| [April 2025 member bulletin](https://web.archive.org/web/20250418191231/https://www.coserv.com/what-to-expect-on-your-april-bill-2/) | `533dcac1a7bce9d10cd8610efe9aa24a61428daf4e11e717ca8d0b381157d93d` |
| [May 2025 delivered-energy components](https://web.archive.org/web/20250520123413if_/https://www.coserv.com/help/how-is-dg-with-buyback-bill-calculated/) | `3eda6e10f2c0f2064b8fffe6bc7047498c8b70b8c59c3a5493a3f23a92e82a6e` |
| [Jun–Jul 2025 commercial rows](https://web.archive.org/web/20250717031048/https://www.coserv.com/service/commercial/commercial-rates/) | `3e52465495f5dbf876723d41e12f1a437cfba42cf41d21fe812936304f1d4363` |
| [Aug–Sep 2025 residential rows](https://web.archive.org/web/20250905123742id_/https://www.coserv.com/service/residential/residential-rates/) | `2137ca2eb7b3c9ff84abfb7a62209040840b83a49792f533b3b7ebfe4ffa760d` |
| [Oct–Nov 2025 residential rows](https://web.archive.org/web/20251118034321/https://www.coserv.com/service/residential/residential-rates/) | `4b1ea31903320f2b225838bab8c729b0cf2a69c4b142287300a128f0ce601a7b` |
| [Nov–Dec 2025 commercial rows](https://web.archive.org/web/20260104014936/https://www.coserv.com/service/commercial/commercial-rates/) | `7b15971ff47cb31ca21ee512eea49db6dbd796cbd3a5cc91251965404eda5296` |
| [Jan 2026 SCRF reset and PCRF](https://web.archive.org/web/20260514015355if_/https://www.coserv.com/what-to-expect-on-your-january-bill-3/) | `54d80e6737fd147abbf16517cd9853b0c08ac291b35a680139fe90e0a15de5e5` |
| [Feb–Mar 2026 commercial rows](https://web.archive.org/web/20260306022814/https://www.coserv.com/service/commercial/commercial-rates/) | `ac09d1f8b7e30ca7b8cfc30eede30741d425d46ddf93e592fee0e810ac7e6488` |
| [Apr–May 2026 residential rows](https://web.archive.org/web/20260514030013if_/https://www.coserv.com/es/servicio/residencial/tarifas-residenciales/) | `51d1be2bd1f530c63a5f5eb7a152a294845490a8b4b2473337b9748d0e90154d` |
| [Jun–Jul 2026 commercial rows](https://web.archive.org/web/20260712085218/https://www.coserv.com/service/commercial/commercial-rates/) | `182f192378d085910f78484199d81c2529cbbac67be964183b8559d0643397dc` |
| [Jul–Aug 2026 commercial rows](https://web.archive.org/web/20260813214752if_/https://www.coserv.com/es/servicio/comercial/tarifas-comerciales/) | `98a68a6ba3d186417b7437520c647f5698b75c1da90a95c16b07c610f6921475` |
| [Sep 2026 member bulletin](https://www.coserv.com/what-to-expect-on-your-september-bill/) | `a77646665cb173c9f77a5a15326a681f559bb294e74aaace077d549ba6d48804` |
| [Oct 2026 member bulletin](https://www.coserv.com/what-to-expect-on-your-october-bill/) | `04cacd1a650dd484bd3098d935ac3fdc683beca144ddc051db327b8cdf8ac8f8` |
| [Oct–Nov 2026 commercial rows](https://www.coserv.com/service/commercial/commercial-rates/) | `92cd1992c44a01f168d84e61f9cc509b764b99ed974a42c97256e285cfbacb40` |
| [Jan 2025 SCRF reset](https://web.archive.org/web/20250109094756/https://www.coserv.com/service/commercial/commercial-rates/) | `2cf00f945f73d6714eb9d2e247d0245a7eb24900ea68619c83fd2deaa818480b` |
| [Nov 2026 member bulletin](https://www.coserv.com/what-to-expect-on-your-november-bill/) | `3c8f09643a07fa1a29ce90735174387c2f45be9f1da50e23f52c1b860b43bf55` |
