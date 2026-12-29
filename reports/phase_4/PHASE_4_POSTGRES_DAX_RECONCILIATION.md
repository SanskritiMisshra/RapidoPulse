# RapidoPulse — Phase 4: PostgreSQL-to-DAX Reconciliation Report

**Project**: RapidoPulse — Mobility Intelligence & Operations Analytics Platform  
**Database Engine**: PostgreSQL `17.12` (`rapidopulse`, schema `analytics`)  
**Connection Account**: `rapidopulse_bi_ro` (least-privilege read-only BI role)  
**Validation Module**: `src/rapidopulse/powerbi/validate_powerbi.py` (`reconcile_dax_with_postgres`)  
**Financial Tolerance**: **`0` paise (`INR 0.00`)**

---

## 1. Executive Reconciliation Verdict

- **Total Independent Reconciliation Controls Executed**: **`24 / 24 PASS`** (`0` failures)
- **Zero-Paise Financial Variance Verified**: **`TRUE` (`0` paise variance across every monetary control)**
- **Method**: Every major DAX measure defined in `powerbi/RapidoPulse.SemanticModel/definition/tables/_Measures.tmdl` was independently evaluated against the exact star-schema tables (`analytics.fact_rides` + `dim_*`) using the exact DAX filter-context semantics (including active `pickup_location_key` vs `USERELATIONSHIP(drop_location_key)`, `is_completed = TRUE`, `is_cancelled = TRUE`, and `int64` integer-paise aggregation) and cross-checked against the Phase 3 validated `analytics.vw_*` BI views under `rapidopulse_bi_ro`.

---

## 2. Detailed 24-Point Reconciliation Matrix

| Check Code | DAX Measure / Control | PostgreSQL Reference View | DAX-Equivalent Result | PostgreSQL View Result | Paise Variance | Status |
|---|---|---|---|---|---:|:---:|
| `P4-REC-01` | Total Rides | `vw_executive_ride_summary.total_bookings` | `50,000` | `50,000` | — | **PASS** |
| `P4-REC-02` | Completed Rides | `vw_executive_ride_summary.completed_bookings` | `44,964` | `44,964` | — | **PASS** |
| `P4-REC-03` | Cancelled Rides | `vw_executive_ride_summary.cancelled_bookings` | `5,036` | `5,036` | — | **PASS** |
| `P4-REC-04` | Completion Rate | `vw_executive_ride_summary.completion_rate_pct` | `89.93%` | `89.93%` | — | **PASS** |
| `P4-REC-05` | Cancellation Rate | `vw_executive_ride_summary.cancellation_rate_pct` | `10.07%` | `10.07%` | — | **PASS** |
| `P4-REC-06` | Gross Completed Booking Value | `vw_executive_ride_summary.gross_completed_booking_value_paise` | `INR 24,612,983.05` | `INR 24,612,983.05` | `0` | **PASS** |
| `P4-REC-07` | Total Recorded Fare | `vw_executive_ride_summary.total_recorded_fare_paise` | `INR 24,612,983.05` | `INR 24,612,983.05` | `0` | **PASS** |
| `P4-REC-08` | Base Ride Charge | `vw_executive_ride_summary.completed_base_ride_charge_paise` | `INR 23,490,488.78` | `INR 23,490,488.78` | `0` | **PASS** |
| `P4-REC-09` | Miscellaneous Charge | `vw_executive_ride_summary.completed_misc_charge_paise` | `INR 1,122,494.27` | `INR 1,122,494.27` | `0` | **PASS** |
| `P4-REC-10` | Cancelled Recorded Fare | `vw_executive_ride_summary.cancelled_recorded_fare_paise` | `INR 0.00` | `INR 0.00` | `0` | **PASS** |
| `P4-REC-11` | Average Completed Fare | `vw_executive_ride_summary.avg_completed_fare_inr` | `INR 547.39` | `INR 547.39` | — | **PASS** |
| `P4-REC-12` | Passenger Gross Booking Value | `vw_service_line_performance (Passenger Mobility)` | `INR 20,926,468.90 (42,541 rides)` | `INR 20,926,468.90 (42,541 rides)` | `0` | **PASS** |
| `P4-REC-13` | Parcel Gross Booking Value | `vw_service_line_performance (Parcel Logistics)` | `INR 3,686,514.15 (7,459 rides)` | `INR 3,686,514.15 (7,459 rides)` | `0` | **PASS** |
| `P4-REC-14` | Service-Category Total (5 tiers) | `vw_service_category_performance` | `INR 24,612,983.05 (50,000)` | `INR 24,612,983.05 (50,000)` | `0` | **PASS** |
| `P4-REC-15` | Payment-Method Total (5 rows) | `vw_payment_method_breakdown` | `INR 24,612,983.05 (50,000)` | `INR 24,612,983.05 (50,000)` | `0` | **PASS** |
| `P4-REC-16` | Pickup & Drop Rides (`USERELATIONSHIP`) | `vw_pickup_drop_locality_analysis` | `pickup=50,000, drop=50,000` | `pickup=50,000, drop=50,000` | `0` | **PASS** |
| `P4-REC-17` | Daily & Hourly Ride + Gross Value | `vw_daily & vw_hourly_ride_distribution` | `50,000 rides / INR 24,612,983.05` | `50,000 rides / INR 24,612,983.05` | `0` | **PASS** |
| `P4-REC-18` | Implausible Speed Rides | `vw_data_quality_monitoring.is_speed_implausible` | `9,855` | `9,855` | — | **PASS** |
| `P4-REC-19` | Speed > 60 km/h Rides | `vw_data_quality_monitoring.is_speed_gt_60_kmh` | `7,559` | `7,559` | — | **PASS** |
| `P4-REC-20` | Extreme Speed (>100 km/h) Rides | `vw_data_quality_monitoring.is_speed_extreme_gt_100_kmh` | `3,293` | `3,293` | — | **PASS** |
| `P4-REC-21` | Low Speed (<3 km/h) Rides | `vw_data_quality_monitoring.is_speed_low_lt_3_kmh` | `2,296` | `2,296` | — | **PASS** |
| `P4-REC-22` | Raw Self-Loop Rides | `vw_data_quality_monitoring.is_self_loop_raw` | `4` | `4` | — | **PASS** |
| `P4-REC-23` | Intra-Area (Base Locality) Rides | `vw_data_quality_monitoring.is_self_loop_base_locality` | `340` | `340` | — | **PASS** |
| `P4-REC-24` | Cancelled Rides with Telemetry | `vw_data_quality_monitoring.is_cancelled_with_telemetry` | `5,036` | `5,036` | — | **PASS** |

---

## 3. Cross-Layer End-to-End Financial Tie-Out (Phase 0 → Phase 4)

| Layer | Total Bookings | Completed | Cancelled | Base Charge (INR) | Misc Charge (INR) | Gross Completed Value (INR) | Variance vs Source |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Phase 0/1 Python Exact Paise** | `50,000` | `44,964` | `5,036` | `23,490,488.78` | `1,122,494.27` | `24,612,983.05` | `0 paise` |
| **Phase 2 PostgreSQL `staging.rides_cleaned`** | `50,000` | `44,964` | `5,036` | `23,490,488.78` | `1,122,494.27` | `24,612,983.05` | `0 paise` |
| **Phase 3 PostgreSQL `analytics.fact_rides`** | `50,000` | `44,964` | `5,036` | `23,490,488.78` | `1,122,494.27` | `24,612,983.05` | `0 paise` |
| **Phase 4 Power BI Desktop Live VertiPaq DAX (`msmdsrv.exe`)** | `50,000` | `44,964` | `5,036` | `23,490,488.78` | `1,122,494.27` | `24,612,983.05` | **`0 paise`** |

---

## 4. Known Exact-Precision Alignment Note

- In Phase 1 (Pandas IEEE-754 float64), `is_speed_low_lt_3_kmh` flagged `2,297` rows because `1` row with exact `3.00 km/h` (`distance_km = 5.00`, `duration_min = 100`) evaluated slightly below `3.0` in binary floating point.
- Both PostgreSQL `analytics.fact_rides` (`NUMERIC` exact decimal) and the Power BI Semantic Model (`decimal` Fixed Decimal + `boolean` flags imported directly from `analytics.fact_rides`) agree identically on **`2,296`** rows strictly `< 3.00 km/h` and **`9,855`** total implausible-speed rows.

*Machine-readable export*: `reports/phase_4/artifacts/dax_postgres_reconciliation.csv`
