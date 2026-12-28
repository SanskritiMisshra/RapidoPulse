# RapidoPulse — Phase 2 PostgreSQL Data Dictionary

Complete column-level specification for all Phase 2 tables across `raw`, `staging`, and `audit`. (`analytics` is reserved empty for Phase 3.)

---

## 1. `raw.rides_source` (Immutable Source Table — 50,000 Rows)

| Column | PostgreSQL Type | Constraints | Description |
|---|---|---|---|
| `ride_id` | `TEXT` | `PRIMARY KEY`, `CHECK (~ '^RD[0-9]{16}$')` | Original 18-char unique booking identifier |
| `services` .. `payment_method` (12 cols) | `TEXT` | `NOT NULL` | Exact verbatim strings from `rides_data.csv` (preserves raw `"nan"`, empty strings `""`, microsecond timestamps, and IEEE 754 drift strings) |
| `source_row_number` | `INTEGER` | `NOT NULL`, `UNIQUE`, `CHECK (>= 1)` | 1-based data row index from source CSV |
| `source_file_name` | `VARCHAR(255)` | `NOT NULL` | Source file basename (`rides_data.csv`) |
| `source_file_sha256` | `CHAR(64)` | `NOT NULL` | Verified SHA-256 digest of immutable source CSV |
| `ingested_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | UTC timestamp of ingestion |
| `etl_run_id` | `UUID` | `NOT NULL REFERENCES audit.etl_runs` | Foreign key to ingesting ETL run |

---

## 2. `staging.rides_cleaned` (Cleaned & Quality-Flagged Table — 50,000 Rows)

> **Financial Precision Rule**: Zero `REAL` or `DOUBLE PRECISION` columns exist anywhere in `staging.rides_cleaned` (verified by `VAL-007`). All monetary amounts are stored as both exact `BIGINT` paise and `NUMERIC(10,2)` INR representing **Gross Completed Booking Value (Assumed INR)** — NOT Rapido net revenue.

| Group | Column | PostgreSQL Type | Nullability & Constraint | Transformation / Rule |
|---|---|---|---|---|
| **Key** | `ride_id` | `CHAR(18)` | `PRIMARY KEY REFERENCES raw.rides_source` | Exact 1:1 grain per booking |
| **Service** | `services` | `VARCHAR(32)` | `NOT NULL`, domain `CHECK` (5 values) | Trimmed original service category (`bike`, `bike lite`, `cab economy`, `auto`, `parcel`) |
| **Service** | `service_line` | `VARCHAR(32)` | `NOT NULL`, domain `CHECK` | `'Parcel Logistics'` if `services = 'parcel'`, else `'Passenger Mobility'` |
| **Service** | `is_parcel_service` | `BOOLEAN` | `NOT NULL` | `services = 'parcel'` |
| **Temporal** | `ride_date` | `DATE` | `NOT NULL` | Cast from ISO `YYYY-MM-DD` (`2024-06-17` to `2024-08-16`) |
| **Temporal** | `ride_time` / `ride_time_raw` | `TIME(0)` / `TEXT` | `NOT NULL` | Truncated to whole seconds; raw microsecond string preserved in `ride_time_raw` |
| **Temporal** | `ride_timestamp` | `TIMESTAMP(0)` | `NOT NULL` | Combined `ride_date + ride_time` |
| **Temporal** | `year_month` / `is_complete_calendar_month` | `CHAR(7)` / `BOOLEAN` | `NOT NULL` | `TRUE` only for `'2024-07'`; `FALSE` for partial boundary months `'2024-06'` & `'2024-08'` |
| **Temporal** | `day_of_week` / `day_of_week_num` / `is_weekend` | `VARCHAR(16)` / `SMALLINT` / `BOOLEAN` | `NOT NULL` | `0=Monday .. 6=Sunday` via `ISODOW - 1`; `is_weekend = (ISODOW >= 6)` |
| **Temporal** | `hour_24` / `day_part` | `SMALLINT` / `VARCHAR(32)` | `NOT NULL` | `0..23`; 4 six-hour day parts |
| **Status** | `ride_status` / `is_completed` / `is_cancelled` | `VARCHAR(16)` / `BOOLEAN` | `NOT NULL`, `chk_status_flags` | `'completed'` (`44,964`) or `'cancelled'` (`5,036`) |
| **Location** | `source_raw` / `destination_raw` | `VARCHAR(128)` | `NOT NULL` | Original locality strings preserved verbatim (`12,982` / `12,977` distinct) |
| **Location** | `source_base_locality` / `destination_base_locality` | `VARCHAR(128)` | `NOT NULL` | Derived by stripping synthetic suffix (`152` base Bangalore localities; **no GPS coordinates fabricated**) |
| **Location** | `source_suffix` / `destination_suffix` / `base_od_corridor` | `VARCHAR(64)` / `VARCHAR(264)` | `NOT NULL` | Stripped suffix (`88` distinct) and `source_base -> dest_base` label |
| **Telemetry** | `duration_min` / `distance_km` | `SMALLINT` / `NUMERIC(6,2)` | `NOT NULL`, `> 0` | Populated for all 50,000 rows including cancelled bookings |
| **Financial** | `ride_charge_paise`, `misc_charge_paise`, `total_fare_paise` | `BIGINT` | `NULL` on cancelled, `>= 0` | Exact integer paise (`ROUND(NUMERIC * 100)::BIGINT`); enforced `ride_charge + misc_charge = total_fare` |
| **Financial** | `ride_charge_inr`, `misc_charge_inr`, `total_fare_inr` | `NUMERIC(10,2)` | `NULL` on cancelled, `>= 0` | Exact `(paise / 100.0)::NUMERIC(10,2)` — **Gross Completed Booking Value, NOT net revenue** |
| **Payment** | `payment_method_raw` / `payment_method_clean` | `TEXT` / `VARCHAR(40)` | `NOT NULL` | Raw literal `"nan"` preserved in `_raw`; normalized to `'Not Applicable (Cancelled)'` in `_clean` |
| **Derived** | `implied_speed_kmh` / `fare_per_km_inr` | `NUMERIC(8,2)` / `NUMERIC(10,2)` | `NOT NULL` / `NULL` on cancelled | `ROUND(distance_km * 60 / duration_min, 2)` and `ROUND(total_fare_inr / distance_km, 2)` |
| **Quality Flags** | `is_speed_implausible` | `BOOLEAN` | `NOT NULL` | `is_speed_gt_60_kmh OR is_speed_low_lt_3_kmh` (`9,855` exact decimal rows) |
| **Quality Flags** | `is_speed_gt_60_kmh` / `is_speed_extreme_gt_100_kmh` / `is_speed_low_lt_3_kmh` | `BOOLEAN` | `NOT NULL` | Exact decimal comparisons: `distance*60 > dur*60` (`7,559`), `> dur*100` (`3,293`), `< dur*3` (`2,296`) |
| **Quality Flags** | `is_self_loop_raw` / `is_self_loop_base_locality` | `BOOLEAN` | `NOT NULL` | `source_raw = destination_raw` (`4`); `source_base = dest_base` (`340`) |
| **Quality Flags** | `is_cancelled_with_telemetry` | `BOOLEAN` | `NOT NULL` | `is_cancelled AND distance_km IS NOT NULL AND duration_min IS NOT NULL` (`5,036`) |
| **Quality Flags** | `is_payment_literal_nan` / `has_total_fare_float_drift` | `BOOLEAN` | `NOT NULL` | Raw `"nan"` (`5,036`); raw `total_fare` `>2` decimals (`10,671`) |
| **Quality Flags** | `is_synthetic_suffix_source` / `_destination` / `is_fare_per_km_extreme` | `BOOLEAN` | `NOT NULL` | Fictional non-Bangalore suffix (`12,304` src); completed fare/km `>100` or `<5` (`7,214`) |
| **Lineage** | `source_file_sha256`, `etl_run_id`, `transformed_at` | `CHAR(64)`, `UUID`, `TIMESTAMPTZ` | `NOT NULL` | Links every staging row back to immutable source checksum and ETL run |

---

## 3. `audit.*` Tables (Execution, Quarantine & Verification Ledger)

- **`audit.etl_runs`**: `run_id (UUID PK)`, `pipeline_name`, `stage`, `started_at`, `ended_at`, `duration_ms`, `source_file_name`, `source_file_sha256`, `rows_read`, `rows_inserted`, `rows_updated`, `rows_rejected`, `status ('RUNNING'|'SUCCESS'|'FAILED')`, `error_detail`, `metadata_json`.
- **`audit.raw_rejected_records`**: `rejection_id (BIGSERIAL PK)`, `run_id`, `rejected_at`, `source_file_name`, `source_line_number`, `raw_payload`, `rejection_reason`.
- **`audit.etl_validation_results`**: `validation_id (BIGSERIAL PK)`, `run_id`, `checked_at`, `check_code`, `check_name`, `severity`, `status ('PASS'|'FAIL'|'WARNING')`, `expected_value`, `actual_value`, `details`.
- **`audit.financial_reconciliation`**: `reconciliation_id (BIGSERIAL PK)`, `run_id`, `reconciled_at`, `control_code`, `control_name`, `lhs_paise`, `rhs_paise`, `diff_paise`, `lhs_inr`, `rhs_inr`, `status ('PASS'|'FAIL')`, `notes`.
