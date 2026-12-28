# Phase 0 Final Gate & Approval Report — RapidoPulse

**Project**: RapidoPulse — Mobility Intelligence & Operations Analytics Platform  
**Audit Role**: Senior Data Engineer, Analytics Architect & Independent Data Quality Auditor  
**Gate Verdict**: **CONDITIONAL GO FOR PHASE 1** *(Approve Technical Platform Engineering; Enforce Strict Synthetic-Data & Revenue Governance)*

---

## 1. Executive Gate Decision

| Gate Criterion | Status | Evidence |
|---|---|---|
| Primary dataset downloaded & verified via official interface | **PASS** | `rides_data.csv` (`6,998,303` bytes, SHA-256 verified via `kagglehub`) |
| All source files inventoried & raw immutability verified | **PASS** | `3/3` raw files intact pre- and post-audit (`raw_integrity_manifest.json`) |
| License & attribution verified | **PASS** | Primary Kaggle dataset: **MIT License** (Vishal Deo Prasad, v1, `2024-08-16`) |
| All 13 columns profiled & documented | **PASS** | `DATA_DICTIONARY.md` & `artifacts/schema_profile.csv` |
| Data quality defects logged without destructive deletion | **PASS** | `8` structured issues (`DQ-001` through `DQ-008`) in `DATA_QUALITY_REPORT.md` |
| Financial & business KPI feasibility established | **PASS** | `9` domains Supported with limitations, `3` Unsupported (`BUSINESS_FEASIBILITY_MATRIX.md`) |
| Secondary dataset audited in strict isolation & compared | **PASS** | `SECONDARY_DATASET_COMPARISON.md` (Primary retained over unlicensed, brand-mismatched secondary) |
| Automated pytest validation suite passing | **PASS** | All Phase 0 tests pass (verified in test run output) |
| No Power BI dashboards or PostgreSQL DDL built prematurely | **PASS** | Deferred pending owner sign-off on this gate |

### Why "Conditional GO" (Not Unconditional GO, and Not NO-GO)?

- **Why NOT NO-GO**: Technically, `rides_data.csv` is 100% readable, schema-consistent, MIT-licensed, cleanly keyed (`ride_id`), arithmetically reconcilable (`ride_charge + misc_charge = total_fare`), and structurally rich enough to build a production-grade end-to-end analytics stack (Excel staging/validation, Python ETL, PostgreSQL star schema, SQL KPI layer, Power BI + DAX semantic model, and statistical audit dashboards).
- **Why CONDITIONAL (Mandatory Guardrails)**: Forensic auditing proved the dataset is **synthetic** (49 Windows timer-tick microseconds, `r = -0.0047` fare-distance correlation, `15.12%` speeds > `60 km/h`, uniform 24-hour demand `p = 0.455`, fictional location suffixes, and zero driver/customer IDs). Proceeding to Phase 1 is safe **only if** the platform enforces five non-negotiable guardrails:
  1. **Explicit Synthetic Provenance Disclosure** in every README, SQL schema comment, and Power BI cover page (never claim official Rapido production data).
  2. **Strict Financial Labeling**: Call `SUM(total_fare)` **Gross Completed Booking Value / Gross Fare Value (Assumed INR)** — never "Rapido Net Revenue" or "Platform Profit".
  3. **Non-Destructive Quality Flagging**: Retain all `50,000` rows in the warehouse and expose explicit quality flags (`is_completed`, `is_speed_implausible`, `is_self_loop`, `is_parcel_service`) rather than silently deleting rows.
  4. **Scope Discipline**: Exclude Driver Performance, Customer Behaviour, Geographic Hotspot GPS maps, Seasonal/Annual Forecasting, and Pricing Elasticity from Phase 1 KPIs.
  5. **Calendar Normalization**: Guard all monthly and day-of-week DAX/SQL visuals against the two partial boundary months (`2024-06` = 14 days, `2024-08` = 16 days) and the 9-weekday vs 8-weekend occurrence imbalance.

---

## 2. Concise Phase 0 Audit Summary

- **Actual Rows & Columns**: `50,000` rows × `13` columns (`44,964` completed rides / `89.93%`; `5,036` cancelled rides / `10.07%`).
- **Dataset Date Range**: `2024-06-17` to `2024-08-16` (`61` distinct continuous calendar dates, `0` missing dates; 1 full month [July 2024] + 2 partial months [June & August 2024]).
- **Key Data Quality Findings**:
  - **Syntactically clean**: `0` read errors, `0` duplicate rows, `0` duplicate `ride_id`s, `0` invalid dates, `0` negative values, `100%` arithmetic reconciliation (`24,612,983.05` total gross fare).
  - **Semantically synthetic**: `total_fare` vs `distance` Pearson `r = -0.0047`; `distance` vs `duration` `r = +0.0089`; `7,559` rides (`15.12%`) imply speeds `> 60 km/h` (max `299.82 km/h`); all `5,036` cancelled rows retain distance/duration and encode `payment_method` as literal `"nan"`; `10,671` rows have IEEE 754 float drift in `total_fare`; `13,364` synthetic locations (`152` Bangalore localities × `88` suffixes incl. `Harbor`/`Cove`/`Dam`) produce `99.99%` single-occurrence routes (`49,993` routes) and `4` self-loop trips; `50,000` timestamps share `49` Windows timer-tick microsecond suffixes.
- **Supported Business KPIs (All with Synthetic/Scope Limitations — 9 Domains)**:
  1. Ride volume & completion rate (`50,000` total; `89.93%` completed)
  2. Service category volume & gross booking share (segmented: Passenger Mobility vs Parcel Logistics)
  3. Gross completed booking value (`24,612,983.05` assumed INR) & base vs misc charge mix (`95.44%` / `4.56%`)
  4. Pickup & drop text frequency (best aggregated to `152` derived base Bangalore localities)
  5. Completed ride distance distribution
  6. Completed ride duration distribution & kinematic anomaly monitoring
  7. Hourly & day-of-week operational slicing (normalized per occurrence, with synthetic-uniformity caveat)
  8. Digital payment rail mix (`Paytm`, `GPay`, `Amazon Pay`, `QR scan`)
  9. Macro cancellation volume & rate (`10.07%`) by service and time
- **Unsupported Business KPIs (3 Domains + Financial Exclusions)**:
  - Driver / Captain performance (no `driver_id`, rating, acceptance, or TAT)
  - Customer behaviour, retention, cohorts, LTV (no `customer_id`)
  - Geographic GPS hotspot / spatial heatmap analysis (no coordinates; fictional suffixes)
  - Rapido net revenue, commission, margin, driver payouts, GST, cancellation root causes, pricing elasticity, and seasonal/annual forecasting
- **Major Risks**:
  1. Misrepresenting synthetic data or gross customer fares as real Rapido operational/financial performance.
  2. Blending `parcel` courier orders with passenger rides without a `service_line` filter.
  3. Misleading MoM or DOW charts caused by partial June/August months and 9-weekday vs 8-weekend calendar counts.
  4. Attempting to geocode raw fictional location strings (`Balagere Harbor`, `Nagawara Dam`).
  5. Including cancelled rides in average distance/duration calculations or failing to clean literal `"nan"` in `payment_method`.

---

## 3. Recommended Phase 1 Warehouse Model (Conceptual Star Schema — Not Yet Built)

Designed specifically around what `rides_data.csv` can defensibly support in PostgreSQL (Phase 1):

- **Staging Table (`stg_rides_raw`)**: 1:1 typed mirror of `rides_data.csv` preserving raw `time_raw`, raw `total_fare_raw`, ingestion batch ID, and source SHA-256 checksum.
- **Fact Table (`fact_rides`)** — *Grain: 1 row per `ride_id` (`50,000` rows)*:
  - Degenerate PK: `ride_id` (`CHAR(18)`)
  - Foreign Keys: `date_key`, `time_key`, `service_key`, `status_key`, `payment_method_key`, `pickup_location_key`, `drop_location_key`
  - Measures: `distance_km` (`NUMERIC(6,2)`), `duration_min` (`SMALLINT`), `ride_charge` (`NUMERIC(10,2)`), `misc_charge` (`NUMERIC(10,2)`), `total_fare` (`NUMERIC(10,2)`), `implied_speed_kmh` (`NUMERIC(8,2)`), `fare_per_km` (`NUMERIC(10,2)`)
  - Audit / Governance Flags: `is_completed`, `is_billable`, `is_parcel_service`, `is_speed_implausible` (`>60 km/h` or `<3 km/h`), `is_self_loop` (`source = destination`)
- **Dimension Tables**:
  - `dim_date`: `date_key`, `full_date`, `year_month`, `day_of_week`, `is_weekend`, `is_complete_calendar_month`
  - `dim_time`: `time_key` (`HH:MM:SS`), `hour_24`, `day_part` (`Late Night`, `Morning`, `Afternoon`, `Evening`)
  - `dim_service`: `service_key`, `service_name`, `service_line` (`Passenger Mobility` vs `Parcel Logistics`)
  - `dim_ride_status`: `status_key`, `ride_status`, `is_completed`
  - `dim_payment_method`: `payment_method_key`, `payment_method` (`Paytm`, `GPay`, `Amazon Pay`, `QR scan`, `Not Applicable (Cancelled)`), `payment_channel_group` (`Digital` vs `Not Applicable`)
  - `dim_location` *(role-playing for pickup & drop)*: `location_key`, `raw_location_name`, `base_locality_name` (derived across `152` Bangalore localities), `location_suffix`, `is_synthetic_suffix` (no fabricated lat/lon columns)

---

## 4. Phase 1 Readiness & Sign-Off Request

**Can Phase 1 safely begin?** **YES — conditionally, upon project-owner approval of the guardrails and recommended star schema above.**

Phase 0 stops here. No PostgreSQL tables, ETL transforms, or Power BI dashboards have been created. Awaiting explicit approval to proceed to Phase 1 (Data Cleaning, Staging ETL & PostgreSQL Star Schema Implementation).
