# TNMP demand-metered commercial retail supply

Ambit Texas, LLC (PUCT certificate 10117) issued two fixed-term TSC electricity facts labels for TNMP commercial premises on May 10, 2025. Both charge $9.99 per billing cycle when imports are below 1,250 kWh. At exactly 1,250 kWh the fee is zero. Actual TNMP delivery charges pass through separately. The published supply prices and terms apply to documented enrollment in the specified edition.

| TNMP contract | REP energy price | Published average ¢/kWh at 1,500 / 2,500 / 3,500 kWh | EFL SHA-256 |
| --- | ---: | --- | --- |
| [TSC 12-month, version TSC1YTCNG12_555_287_1250510](https://mediaserver.ambitenergy.com/Media/Get/TSC1YTCNG12_555_287_1/EN) | 12.90¢/kWh | 20.7 / 19.7 / 19.7 | cb2ee9975fe5cc29bd2e7c2b677ba22df17b261d1b30a3a01229c8832489b2fe |
| [TSC 24-month, version TSC24MTCNG24_557_287_1250510](https://mediaserver.ambitenergy.com/Media/Get/TSC24MTCNG24_557_287_1/EN) | 11.50¢/kWh | 19.3 / 18.3 / 18.3 | 4606dadd8013e4037ebc70df851bd2c1a16e1b6db2fae2789b8004448e63a698 |

The printed TNMP examples assume 7, 11 and 16 kW at those usage levels. Each includes $24.56/month, $0.000961/kWh and $13.058096/kW for delivery. For the 24-month label at 2,500 kWh and 11 kW, supply is $287.50 and illustrative delivery is $170.601556, yielding 18.3¢/kWh at the published precision. Each example reconciles independently. Use the dated TNMP tariff and actual billing determinants for study bills. [Demand-example tests](../test/test_tnmp_tx_business_retail.py)

The commercial terms and PUCT small-commercial definition require documented nonresidential demand below 50 kW during the applicable 12-month period. The ordinary account is unaggregated. The signed enrollment, exact EFL version, meter, effective service start and term end establish eligibility. A new customer's term starts at the meter read. For an existing member switching products, the terms start the new plan within 24 hours of the request. The original term can continue into 2026. Renewal, amended energy prices, move-in/out charges, optional payment arrangements, and local or government adjustments require separate account evidence. Both EFLs decline to purchase exported energy. [Ambit commercial terms, SCTOS110724](https://mediaserver.ambitenergy.com/Media/Get/TSCTermsOfService/EN) · [PUCT small commercial customer definition](https://www.puc.texas.gov/agency/rulesnlaws/subrules/electric/25.471/25.471.pdf)

The two EFLs, commercial terms and extracted text are retained in the ignored evidence directory `.cache/tnmp_tx/business_retail/`. SHA-256 of the common terms is `5f07a7a0f47dbe0623a0a2d1f93f875e26cfa02043a08442bc39a23e2d97a661`.
