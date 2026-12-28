# Secondary Dataset Comparison Report — RapidoPulse Phase 0

**Strict Isolation Notice**: The secondary dataset (`data/raw/secondary/Sheet_1 (Bookings Data).xlsx`) was inspected completely independently of the primary Kaggle dataset (`data/raw/primary/rides_data.csv`). The two datasets have **not** been joined, concatenated, or blended in any way.

Machine-readable secondary audit: [`artifacts/phase0_secondary_audit.json`](artifacts/phase0_secondary_audit.json)

## 1. Source Overview & Side-by-Side Comparison

| Dimension | Primary Dataset (Kaggle) | Secondary Reference Dataset (GitHub) |
|---|---|---|
| **Source URL** | `kaggle.com/datasets/vishaldeoprasad/bangalore-rapido-ride-services-dataset` | `github.com/AayushSingh098/Rapido-Ride-Booking-Analysis` |
| **File & Format** | `rides_data.csv` (UTF-8 CSV, `6.67 MB`) | `Sheet_1 (Bookings Data).xlsx` (Excel XLSX, `11.73 MB`, 3 sheets: `July`, `Sheet1`, `Sheet2`) |
| **License & Governance** | **MIT License** (explicit, permissive with attribution) | **None (`license: null`)** — All Rights Reserved by default (**governance blocker**) |
| **Claimed vs Verified Row Count** | Claimed ~50,000 / Verified **`50,000`** | Claimed `100,000+` / XML allocates `103,024`, but **`31,823` trailing rows are blank** — Verified **`71,201`** populated rows |
| **Column Count** | **13** | **20** populated columns (+1 blank trailing XML col; `Vehicle Images` is 100% empty) |
| **Date Range & Duration** | `2024-06-17` to `2024-08-16` (**61 days**; 1 full + 2 partial months) | `2024-07-01` to `2024-07-31` (**31 days**; July 2024 only) |
| **Exact Duplicate Rows / Duplicate IDs** | `0` / `0` (`ride_id` 100% unique) | `0` / `0` (`Booking_ID` 100% unique) |
| **Brand / Domain Alignment (Rapido)** | **High**: `bike`, `bike lite`, `auto`, `cab economy`, `parcel` | **Mismatched (Ola taxonomy)**: `Auto`, `Bike`, `eBike`, `Mini`, `Prime Sedan`, `Prime Plus`, `Prime SUV` (no `parcel` or `bike lite`) |
| **Authenticity / Synthetic Markers** | **Synthetic**: fare–distance `r = -0.0047`, flat hourly/daily distributions, 49 Windows timer-tick microseconds, fictional location suffixes | **Also Synthetic**: completed `Booking_Value` vs `Ride_Distance` `r = 0.000299`, uniform ~10,170 rows across each of 7 vehicle types |
| **Missing Value / Null Encoding** | Clean empty strings for fares; literal `"nan"` in `payment_method` on `5,036` cancelled rows | Literal string `"null"` across **9 columns** (`V_TAT`, `C_TAT`, cancellation reasons, `Incomplete_Rides`, `Payment_Method`, ratings) |
| **Financial Hygiene on Cancelled Rides** | **Clean**: `0` cancelled rides carry fare values (`total_fare` populated only for `completed`) | **High Financial Trap**: All **`26,930`** unsuccessful/cancelled rows still carry positive `Booking_Value` (`100–2,999`), inflating naive revenue sums by ~38% |
| **Fare Breakdown** | `ride_charge` + `misc_charge` = `total_fare` (reconciles 100%) | Single `Booking_Value` integer (`100–2,999`); no base/surcharge split |
| **Payment Methods** | 4 digital only (`Paytm`, `GPay`, `Amazon Pay`, `QR scan`) — missing Cash/Card | 4 realistic rails (`Cash` 24,166, `UPI` 17,974, `Credit Card` 1,683, `Debit Card` 448) |
| **Booking Status Granularity** | Binary: `completed` (89.93%), `cancelled` (10.07%) | 4-state: `Success` (62.18%), `Canceled by Driver` (17.88%), `Canceled by Customer` (10.13%), `Driver Not Found` (9.81%) |
| **Cancellation Root Causes** | **Absent** | **Present**: 5 customer reasons, 4 driver reasons, 3 incomplete-ride reasons |
| **Turnaround Times (TAT)** | **Absent** (has trip `duration` 10–119 min instead) | `V_TAT` & `C_TAT` present (no trip duration column!) |
| **Customer Identifier (`Customer_ID`)** | **Absent** | **Present**: `68,516` distinct customers (`1.039` bookings/customer; `2,685` repeat rows) |
| **Driver Identifier (`Driver_ID`)** | **Absent** | **Absent** (has `Driver_Ratings` aggregated by vehicle type, still no individual driver ID!) |
| **Ratings** | **Absent** | `Driver_Ratings` & `Customer_Rating` present on completed rides (`44,271` rows) |
| **Geographic Locations** | `13,364` synthetic strings (`152` Bangalore localities × `88` suffixes, incl. fictional `Harbor`/`Cove`); no coordinates | **`50` clean real Bangalore localities** (e.g., `BTM Layout`, `Indiranagar`, `HSR Layout`, `Electronic City`); still no coordinates |

## 2. Analytical Capability Comparison Matrix

| Business Analytics Capability | Primary Dataset (Kaggle) | Secondary Dataset (GitHub) |
|---|---|---|
| Ride volume analysis | Supported with limitations (61 days) | Supported with limitations (31 days only; 71,201 actual rows) |
| Service category performance | Supported with limitations (true Rapido services incl. parcel) | Supported with limitations (Ola vehicle tiers, not Rapido) |
| Gross booking value & fare breakdown | Supported with limitations (clean base + misc split, $0 on cancelled) | Supported with limitations (no split; must filter `Booking_Status='Success'` to avoid 26,930 cancelled rows) |
| Ride distance analysis | Supported with limitations (`1–50 km` float) | Supported with limitations (`0–49 km` int) |
| Ride duration analysis | Supported with limitations (`10–119 min`) | **Unsupported** (only `V_TAT`/`C_TAT` arrival waits exist, no trip duration) |
| Peak-hour / multi-month temporal view | Supported with limitations (61 days, flat synthetic) | Limited to 1 month (July 2024 only) |
| Payment channel mix | Limited (4 digital rails; no Cash) | Better realism (Cash + UPI + Credit/Debit Card) |
| Cancellation root-cause analysis | Macro rate only (`10.07%`) | **Much richer**: actor split + 9 reason codes + incomplete ride reasons |
| Customer behaviour (repeat/top customers) | **Unsupported** | **Partially supported** (`Customer_ID` exists, though low 3.9% repeat density in 1-month window) |
| Driver performance (individual captain) | **Unsupported** | **Still Unsupported** (no `Driver_ID`; only vehicle-level ratings & aggregate driver cancels) |
| Geographic hotspot / OD corridors | Severely sparse (`49,993` unique routes); needs suffix stripping | Cleaner `50 × 50` real Bangalore locality matrix (still lacks lat/lon) |

## 3. Selection Recommendation

**Recommendation: Proceed with the Primary Kaggle Dataset (`rides_data.csv`) as the Phase 1 dataset of record.**

Rationale:
1. **Legal & License Safety**: The primary dataset carries an explicit **MIT License**; the secondary GitHub repository has **no license (`null`)**, creating unacceptable legal/governance risk for a portfolio or enterprise reference platform.
2. **Domain Fidelity to Rapido**: The primary dataset models Rapido's actual product mix (`bike`, `bike lite`, `auto`, `cab economy`, `parcel`), whereas the secondary workbook is visibly a truncated copy (`71,201` populated rows + `31,823` blank rows) of the well-known synthetic **Ola Bengaluru** dataset (`Mini`, `Prime Sedan`, `Prime Plus`, `Prime SUV`).
3. **Longer Temporal Horizon & Cleaner Financial Semantics**: The primary dataset spans **61 days** (vs 31 days), preserves **trip duration**, splits `ride_charge` + `misc_charge`, and does not pollute cancelled rides with positive booking values.
4. **No Authenticity Advantage in Secondary**: Switching to the secondary dataset would **not** solve synthetic economic decoupling (`r = 0.000299` between `Booking_Value` and `Ride_Distance`) and would **still** not unlock individual driver performance (`Driver_ID` is absent in both).

**Future Alternative Path**: Keep `SECONDARY_DATASET_COMPARISON.md` as an archived architectural trade-off study. Only consider adopting a richer booking schema in a future Phase 2/v2 expansion if an explicitly open-licensed (`MIT`/`CC0`/`CC-BY`) dataset with verified `driver_id`, `customer_id`, realistic pricing mechanics, and coordinates is sourced.
