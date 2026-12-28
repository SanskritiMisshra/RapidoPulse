# RapidoPulse — Phase 3 Analytics Schema Data Dictionary

Complete column-level documentation for all 7 star-schema tables and 10 analytical SQL views in `analytics`. Zero `REAL` or `DOUBLE PRECISION` columns exist anywhere in `analytics` (verified by `STAR-005`).

---

## 1. Dimension Tables

### `analytics.dim_date` (61 rows)
| Column | Type | Key / Constraint | Description |
|---|---|---|---|
| `date_key` | `INTEGER` | `PK` | Smart date key (`YYYYMMDD`, e.g., `20240701`) |
| `actual_date` | `DATE` | `NOT NULL UNIQUE` | Calendar date (`2024-06-17` to `2024-08-16`) |
| `day_of_month` | `SMALLINT` | `1..31` | Day of calendar month |
| `day_of_week_num` | `SMALLINT` | `0..6` | `0=Monday .. 6=Sunday` (`ISODOW - 1`) |
| `day_name` | `VARCHAR(16)` | `NOT NULL` | Full weekday name (`Monday`..`Sunday`) |
| `month_num` / `month_name` | `SMALLINT` / `VARCHAR(16)` | `NOT NULL` | Calendar month number (`6,7,8`) and name (`June`, `July`, `August`) |
| `year_month` | `CHAR(7)` | `NOT NULL` | ISO `YYYY-MM` (`2024-06`, `2024-07`, `2024-08`) |
| `quarter_num` / `quarter_label` | `SMALLINT` / `CHAR(7)` | `NOT NULL` | Calendar quarter (`2,3`) and label (`2024-Q2`, `2024-Q3`) |
| `year_num` / `iso_week_num` | `SMALLINT` | `NOT NULL` | Calendar year (`2024`) and ISO week (`25..33`) |
| `is_weekend` | `BOOLEAN` | `NOT NULL` | `TRUE` for Saturday & Sunday |
| `is_complete_month` / `month_completeness_label` | `BOOLEAN` / `VARCHAR(24)` | `NOT NULL` | `TRUE` / `'Complete Month'` for July 2024 only; `FALSE` / `'Partial Month'` for June & August |

### `analytics.dim_time` (1,440 rows — Minute-of-Day Grain)
| Column | Type | Key / Constraint | Description |
|---|---|---|---|
| `time_key` | `SMALLINT` | `PK` (`0..2359`) | Smart `HHMM` key (`hour_24 * 100 + minute_of_hour`) |
| `hour_24` / `minute_of_hour` | `SMALLINT` | `0..23` / `0..59` | Clock hour and minute |
| `minute_of_day` | `SMALLINT` | `UNIQUE` (`0..1439`) | Sequential minute offset from midnight |
| `time_label` | `CHAR(5)` | `UNIQUE` | `HH:MM` formatted label (`00:00`..`23:59`) |
| `hour_bucket` | `VARCHAR(16)` | `NOT NULL` | `00:00 - 00:59` .. `23:00 - 23:59` |
| `time_of_day_classification` | `VARCHAR(32)` | `CHECK` (4 neutral blocks) | `Late Night (00-05)`, `Morning (06-11)`, `Afternoon (12-17)`, `Evening (18-23)` |

### `analytics.dim_service` (5 rows)
| Column | Type | Key / Constraint | Description |
|---|---|---|---|
| `service_key` | `SMALLINT` | `PK` (`1..5`) | Deterministic surrogate key |
| `original_service_name` | `VARCHAR(32)` | `UNIQUE` | Exact CSV value (`auto`, `bike`, `bike lite`, `cab economy`, `parcel`) |
| `service_line` | `VARCHAR(32)` | `CHECK` | `'Passenger Mobility'` (4 services) or `'Parcel Logistics'` (`parcel`) |
| `display_name` | `VARCHAR(48)` | `UNIQUE` | BI display label (`Auto`, `Bike`, `Bike Lite`, `Cab Economy`, `Parcel`) |
| `is_parcel_service` | `BOOLEAN` | `NOT NULL` | `TRUE` for `parcel`, `FALSE` for passenger categories |

### `analytics.dim_ride_status` (2 rows)
| Column | Type | Key / Constraint | Description |
|---|---|---|---|
| `status_key` | `SMALLINT` | `PK` (`1, 2`) | `1=completed`, `2=cancelled` |
| `original_status` / `display_status` | `VARCHAR` | `UNIQUE` | Raw status and Title Case label |
| `is_completed` / `is_cancelled` | `BOOLEAN` | Mutually exclusive `CHECK` | Binary completion indicators |

### `analytics.dim_payment_method` (5 rows)
| Column | Type | Key / Constraint | Description |
|---|---|---|---|
| `payment_method_key` | `SMALLINT` | `PK` (`1..5`) | Deterministic surrogate key |
| `payment_method_clean` | `VARCHAR(40)` | `UNIQUE` | `Amazon Pay`, `GPay`, `Paytm`, `QR scan`, `Not Applicable (Cancelled)` |
| `payment_channel_group` | `VARCHAR(32)` | `CHECK` | `'Digital / UPI-Wallet'` vs `'Not Applicable'` |
| `is_applicable_payment` | `BOOLEAN` | `NOT NULL` | `TRUE` for 4 digital rails; `FALSE` for cancelled N/A |

### `analytics.dim_location` (13,364 rows — Role-Playing for Pickup & Drop)
| Column | Type | Key / Constraint | Description |
|---|---|---|---|
| `location_key` | `INTEGER` | `PK` (`1..13,364`) | Deterministic surrogate key (union of pickup & drop strings) |
| `original_locality_name` | `VARCHAR(128)` | `UNIQUE` | Exact untouched locality string from CSV |
| `derived_base_locality` | `VARCHAR(128)` | `NOT NULL` | Derived base Bangalore locality (`152` distinct values) |
| `extracted_suffix` | `VARCHAR(64)` | `NOT NULL` | Stripped suffix (`88` distinct values) |
| `is_locality_normalized` | `BOOLEAN` | `NOT NULL` | `TRUE` when suffix was stripped (`100%` of 13,364 rows) |
| `is_synthetic_non_bangalore_suffix` | `BOOLEAN` | `NOT NULL` | Flags fictional landlocked suffixes (`Harbor`, `Pier`, `Quay`, `Cove`, `Dam`, `Mews`, etc.) |
| `is_duplicate_generator_base_locality` | `BOOLEAN` | `NOT NULL` | Flags the 7 generator-duplicated base areas (`Kothanur`, `Ramamurthy Nagar`, `Banaswadi`, `Kalyan Nagar`, `HRBR Layout`, `Hulimavu`, `Gottigere`) |

---

## 2. Fact Table: `analytics.fact_rides` (50,000 Rows — Grain: 1 Row per `ride_id`)

| Group | Columns | PostgreSQL Types | Governance / Rules |
|---|---|---|---|
| **PK & FKs** | `ride_id`, `date_key`, `time_key`, `service_key`, `status_key`, `payment_method_key`, `pickup_location_key`, `drop_location_key` | `CHAR(18)`, `INTEGER`, `SMALLINT` | Strict FK constraints to all 6 dimensions (role-playing `dim_location`) |
| **Trip Measures** | `distance_km`, `duration_min`, `implied_speed_kmh`, `fare_per_km_inr` | `NUMERIC(6,2)`, `SMALLINT`, `NUMERIC(8,2)`, `NUMERIC(10,2)` | Distance/duration present on all 50,000 rows; `fare_per_km_inr` NULL on cancelled |
| **Monetary Measures** | `base_ride_charge_inr`, `misc_charge_inr`, `total_recorded_fare_inr`, `base_ride_charge_paise`, `misc_charge_paise`, `total_fare_paise` | `NUMERIC(10,2)`, `BIGINT` | NULL on cancelled; `base + misc = total` enforced via `CHECK`; **Gross Completed Booking Value — NOT net revenue** |
| **Indicators** | `is_completed`, `is_cancelled`, `is_parcel_service` | `BOOLEAN` | Mirrors dimension flags for fast partial-index predicates |
| **12 Quality Flags** | `is_speed_implausible`, `is_speed_gt_60_kmh`, `is_speed_extreme_gt_100_kmh`, `is_speed_low_lt_3_kmh`, `is_self_loop_raw`, `is_self_loop_base_locality`, `is_cancelled_with_telemetry`, `is_payment_literal_nan`, `has_total_fare_float_drift`, `is_synthetic_suffix_source`, `is_synthetic_suffix_destination`, `is_fare_per_km_extreme` | `BOOLEAN` | Preserved row-for-row identically from `staging.rides_cleaned` (`STAR-006`) |
| **Lineage** | `source_file_sha256`, `etl_run_id`, `loaded_at` | `CHAR(64)`, `UUID`, `TIMESTAMPTZ` | Traceable to `audit.etl_runs` and immutable source CSV SHA-256 |

---

## 3. Analytical SQL Views (`analytics.vw_*` — 10 Views)

| View Name | Row Count | Grain | BI Role Access (`rapidopulse_bi_ro`) |
|---|---:|---|---|
| `analytics.vw_executive_ride_summary` | `1` | Overall platform window | `SELECT` Verified |
| `analytics.vw_completed_vs_cancelled_metrics` | `2` | Ride status | `SELECT` Verified |
| `analytics.vw_service_line_performance` | `2` | Service line (`Passenger` vs `Parcel`) | `SELECT` Verified |
| `analytics.vw_service_category_performance` | `5` | Service category | `SELECT` Verified |
| `analytics.vw_gross_completed_booking_value` | `6` | Calendar month × service line | `SELECT` Verified |
| `analytics.vw_payment_method_breakdown` | `5` | Normalized payment method | `SELECT` Verified |
| `analytics.vw_pickup_drop_locality_analysis` | `152` | Derived base Bangalore locality | `SELECT` Verified |
| `analytics.vw_daily_ride_distribution` | `61` | Calendar date | `SELECT` Verified |
| `analytics.vw_hourly_ride_distribution` | `24` | Hour of day (`00..23`) | `SELECT` Verified |
| `analytics.vw_data_quality_monitoring` | `12` | Quality flag definition | `SELECT` Verified |
