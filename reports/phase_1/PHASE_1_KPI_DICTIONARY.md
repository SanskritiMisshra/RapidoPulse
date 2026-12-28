# RapidoPulse — Phase 1 KPI & Metric Dictionary

Every metric implemented in `src/rapidopulse/eda/metrics.py`, `excel/RapidoPulse_Business_Analytics.xlsx`, and `notebooks/01_business_eda.ipynb` follows the standardized definitions, calculation grains, mandatory filters, and precision rules below.

## 1. Financial Precision & Governance Rules

- **Integer-Paise Arithmetic**: All monetary aggregations convert raw INR strings to exact integer paise (`1 INR = 100 paise`, `ROUND_HALF_UP`) before summing, eliminating IEEE 754 drift observed in `10,671` raw `total_fare` records.
- **Revenue Terminology Guardrail**: `SUM(total_fare)` MUST be labeled **Gross Completed Booking Value** or **Completed-Ride Gross Fare Value (Assumed INR)** — **NEVER** "Rapido Net Revenue", "Platform Revenue", or "Profit".

## 2. Official Phase 1 KPI Catalog

| Metric ID | KPI Name | Formula / Calculation | Grain | Mandatory Filter | Unit / Format | Verified Phase 1 Value | Governance & Caveat |
|---|---|---|---|---|---|---:|---|
| **KPI-001** | Total Bookings | `COUNT(ride_id)` | 1 row = 1 booking | None (all rows retained) | Integer (`#,##0`) | `50,000` | Includes both completed and cancelled bookings across 61 days. |
| **KPI-002** | Completed Bookings | `COUNT(ride_id)` | Booking | `ride_status = 'completed'` | Integer (`#,##0`) | `44,964` | Required denominator for realized fare, distance, duration, and payment KPIs. |
| **KPI-003** | Cancelled Bookings | `COUNT(ride_id)` | Booking | `ride_status = 'cancelled'` | Integer (`#,##0`) | `5,036` | Lacks customer vs driver attribution and reason codes. |
| **KPI-004** | Completion Rate | `Completed Bookings / Total Bookings` | Window / Segment | All rows in segment | Percent (`0.00%`) | `89.93%` | Uniform ~90% across services (`p = 0.306`). |
| **KPI-005** | Cancellation Rate | `Cancelled Bookings / Total Bookings` | Window / Segment | All rows in segment | Percent (`0.00%`) | `10.07%` | Macro cancellation rate only; no actor breakdown. |
| **KPI-006** | Total Recorded Fare (All Bookings) | `SUM(total_fare_paise) / 100` | Booking | None (NULLs ignored) | Assumed INR (`#,##0.00`) | `INR 24,612,983.05` | Reconciles identically to KPI-007 because cancelled fare = INR 0.00. |
| **KPI-007** | Completed-Ride Gross Fare Value | `SUM(total_fare_paise) / 100` | Booking | `ride_status = 'completed'` | Assumed INR (`#,##0.00`) | `INR 24,612,983.05` | **NOT Rapido net revenue** (no commission/payout/GST columns exist). |
| **KPI-008** | Base Ride Charge (Completed) | `SUM(ride_charge_paise) / 100` | Booking | `ride_status = 'completed'` | Assumed INR (`#,##0.00`) | `INR 23,490,488.78` | `95.44%` of gross completed fare. |
| **KPI-009** | Miscellaneous Charge (Completed) | `SUM(misc_charge_paise) / 100` | Booking | `ride_status = 'completed'` | Assumed INR (`#,##0.00`) | `INR 1,122,494.27` | `4.56%` of gross completed fare (`8` rides have `0.00`). |
| **KPI-010** | Cancelled-Booking Recorded Fare | `SUM(total_fare_paise) / 100` | Booking | `ride_status = 'cancelled'` | Assumed INR (`#,##0.00`) | `INR 0.00` | Verified zero revenue contamination on cancelled rows. |
| **KPI-011** | Average Completed-Ride Fare | `KPI-007 / KPI-002` | Booking | `ride_status = 'completed'` | Assumed INR (`#,##0.00`) | `INR 547.39` | Flat across all 5 services (`INR 544.15–548.83`; Kruskal `p = 0.906`). |
| **KPI-012** | Median Completed-Ride Fare | `PERCENTILE_CONT(0.50, total_fare)` | Booking | `ride_status = 'completed'` | Assumed INR (`#,##0.00`) | `INR 544.92` | Matches mean closely due to symmetric uniform distribution. |
| **KPI-013** | Passenger Mobility Gross Fare | `SUM(total_fare_paise) / 100` | Service Line | `is_completed AND services != 'parcel'` | Assumed INR (`#,##0.00`) | `INR 20,926,468.90` | `85.02%` of gross booking value (`38,217` completed rides). |
| **KPI-014** | Parcel Logistics Gross Fare | `SUM(total_fare_paise) / 100` | Service Line | `is_completed AND services = 'parcel'` | Assumed INR (`#,##0.00`) | `INR 3,686,514.15` | `14.98%` of gross booking value (`6,747` completed orders). |
| **KPI-015** | Avg Completed Distance | `AVG(distance)` | Booking | `ride_status = 'completed'` | km (`0.00`) | `25.50 km` | Must exclude cancelled rows (which retain quoted distances). |
| **KPI-016** | Avg Completed Duration | `AVG(duration)` | Booking | `ride_status = 'completed'` | minutes (`0.00`) | `64.37 min` | Must exclude cancelled rows; independent of distance (`r = 0.008`). |
| **KPI-017** | Implied Average Speed | `distance / (duration / 60.0)` | Booking | `duration > 0` | km/h (`0.00`) | Median `23.85` / Mean `35.31` (all) | Diagnostic metric; `15.12%` exceed `60 km/h` urban ceiling. |
| **KPI-018** | Implausible-Speed Rate (`>60 km/h`) | `COUNT(implied_speed_kmh > 60) / COUNT(*)` | Booking | All rows (also reported completed-only) | Percent (`0.00%`) | `15.12%` (`7,559` all; `6,777` comp) | Non-destructive flag `is_speed_gt_60_kmh`; uniform across services (`p = 0.294`). |
| **KPI-019** | Normalized Daily Bookings (Monthly) | `Monthly Total Bookings / Observed Active Days` | Calendar Month | Explicit `Complete Month` vs `Partial Month` tag | Bookings/day (`0.00`) | Jun `805.50`, Jul `824.26`, Aug `823.19` | Mandatory normalization to prevent partial-month visual distortion. |
| **KPI-020** | Normalized DOW Bookings | `DOW Total Bookings / Distinct Calendar Occurrences` | Day of Week | Grouped by `day_of_week` | Bookings/occ (`0.00`) | WD `819.47` vs WE `820.25` | Corrects 9-weekday vs 8-weekend calendar occurrence imbalance. |
| **KPI-021** | Derived Base Locality Touchpoints | `Pickup Count + Drop Count` | Derived Base Locality | Suffix stripped via `parse_derived_location` | Integer (`#,##0`) | Top: `Ramamurthy Nagar` (`1,313`) | Top 7 localities are ~2× inflated by generator duplicate-list artifact; no GPS coords. |
| **KPI-022** | Digital Payment Share (Completed) | `Channel Completed Bookings / KPI-002` | Payment Rail | `ride_status = 'completed'` | Percent (`0.00%`) | `24.81%–25.16%` across 4 rails | Excludes `5,036` cancelled rows (`Not Applicable (Cancelled)`); Cash/Card absent. |

## 3. Non-Destructive Quality Flag Dictionary

All 13 boolean/diagnostic flags attached in `src/rapidopulse/eda/extracts.py`:
- `is_completed`, `is_cancelled`, `is_parcel_service`
- `payment_method_is_literal_nan` (`5,036` rows)
- `total_fare_has_float_drift` (`10,671` rows)
- `is_fare_reconciled` (`50,000` / `50,000` True)
- `is_speed_gt_60_kmh` (`7,559`), `is_speed_gt_100_kmh` (`3,293`), `is_speed_lt_3_kmh` (`2,297`), `is_speed_implausible` (`9,856`)
- `is_cancelled_with_telemetry` (`5,036`), `is_self_loop_raw` (`4`), `is_self_loop_base_locality` (`340`)
- `is_synthetic_suffix_source` (`12,304`), `is_fare_per_km_extreme` (`7,214`), `is_complete_calendar_month` (`25,552` True / `24,448` Partial)
