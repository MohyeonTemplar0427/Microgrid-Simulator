# Pedernales Electric Cooperative, Texas

The regional browser and queued study worker calculate PEC's flat-rate **Residential, Farm and Ranch** (§500.2.1, RFR), **single-phase Small Power** (§500.3.1, SP1) and **three-phase Small Power** (SP3) for ordinary grid-only accounts. PEC supplies and delivers the electricity. ERCOT is the grid operator. The account, meter classification and tax jurisdiction require their own evidence. The illustrative site does not select these facts or a wholesale settlement point.

## What the result covers

Each regular, complete calendar service month has a fixed service availability charge and three per-kWh lines for delivery, flat base power and the transmission cost of service pass-through (TCOS). Documented residential paperless billing and bank-draft credits reduce the subtotal. The result is a **recurring-charge subtotal**. Municipal franchise fees, applicable sales taxes and other account-specific charges can change the member's actual bill.

| Effective date | Residential, Farm and Ranch | Single-phase Small Power | Three-phase Small Power |
| --- | --- | --- | --- |
| January 1, 2025 opening rates | $22.50/month and $0.028405/kWh delivery | $37.50/month and $0.021977/kWh delivery | Same under the common Small Power schedule |
| March 1, 2025 | $32.50/month and $0.022546/kWh delivery | $37.50/month and $0.007849/kWh delivery | $57.50/month and $0.026506/kWh delivery under §500.3.2 |
| March 1, 2026 | Flat base power increased from $0.061900 to $0.065900/kWh | Same flat base power change | Same flat base power change |

The March 2025 change also raised flat base power from $0.058500 to $0.061900/kWh across the schedules. TCOS has its own effective dates. All three entries support the 23 complete service months from January 2025 through November 2026. The following TCOS amounts are dollars per kWh.

| January–May 2025 | June–September 2025 | October 2025–May 2026 | June–September 2026 | October–November 2026 |
| ---: | ---: | ---: | ---: | ---: |
| 0.023644 | 0.013909 | 0.019930 | 0.013900 | 0.020688 |

A utility bill spanning a rate change may show two rates for actual service on either side. This implementation accepts complete calendar months, with their actual interval counts in America/Chicago, and blocks irregular read cycles, TOU, generation, storage and export. See the [dated rate ledger](PEC_Texas_Rates.md) and [account requirements](PEC_Texas_Accounts.md).

## How the 50 kW check works

Both Small Power entries require documented PEC Small Power assignment and a 12-month average of monthly maximum **hourly** demand below 50 kW. An hourly maximum reaching 50 kW during a month can cause PEC to move the account to Large Power even when its average is lower. The study requires a documented PEC decision for each billed month whose 12-month history contains such a peak. An account that has moved to Large Power needs a documented return to Small Power. The 50 kW rule determines eligibility. There is no $/kW demand line on this flat-rate plan.

The first study month uses the preceding eleven dated meter peaks. Each following month uses the previous ten and the latest measured or modeled hourly maximum. Hypothetical histories and native-load profiles in example studies are labeled as such. A real account needs its own records.

## Validation

The December 2, 2026 candidate used engine `ad6c662ab2af831b379a3e912a505a25efacdce4fc5b71b21ffeccf8e4301602` and frontend `3f93ba2e90e6e5b285255f58c7e069fae0f65b3e4a7fcfd859671615fae68c6d`. The focused launcher passed 113 tests. The two selected historical matrices ran each plan over full-year 2025 and January–November 2026. Across the four studies, all 134,208 quarter-hours passed representative split-phase OpenDSS replay. An independent Decimal calculation reconciled 46 monthly subtotals, 230 component lines and the Small Power demand histories from the saved inputs and results.

| Hypothetical account, grid-only recurring subtotal | Full-year 2025 | January–November 2026 |
| --- | ---: | ---: |
| Residential, Farm and Ranch | $1,818.42 | $1,699.80 |
| Single-phase Small Power | $2,629.68 | $2,401.85 |

Both October 2025 PEC bill examples reconcile to their published current charges. In the June 2025 example, the printed delivery and flat base power charges each exceed the calculation from printed kWh by one cent. The transmission lines match. Details and original bills are in the [independent benchmarks](PEC_Texas_Benchmarks.md).

Browser acceptance restored a March 2026 SP1 account with all eleven meter peaks, submitted the study, saved the result, switched to the residential result and reopened the $227.30 commercial subtotal. The rerun reproduced the original bill and all seven CSV tables byte-for-byte. The focused suite also checked the ZIP response against the individual table endpoints.

The private evidence directory is `.cache/pec_tx/`. It contains the [candidate fingerprints](../.cache/pec_tx/pin.json), [selected tests](../.cache/pec_tx/focused/report.json), [2025 matrix](../.cache/pec_tx/annual25/validation.json), [2026 matrix](../.cache/pec_tx/ytd26/validation.json), [independent rebill](../.cache/pec_tx/independent/rebill-receipt.json) and [browser receipt](../.cache/pec_tx/browser-receipt.json). The two matrix runs overlapped, with elapsed times of 45.3 and 44.2 seconds respectively. The focused launcher took 8.8 seconds. The selected scope excludes the release suite, unrelated historical matrices and desktop GUI tests.
