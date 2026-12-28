# Data Quality Audit Report — RapidoPulse Phase 0

Machine-readable defect register: [`artifacts/data_quality_issues.csv`](artifacts/data_quality_issues.csv)  
Full diagnostic JSON: [`artifacts/phase0_primary_audit.json`](artifacts/phase0_primary_audit.json)

## 1. Executive Summary

At the **syntactic / structural layer**, `rides_data.csv` is remarkably clean: `0` read errors, `0` duplicate rows, `0` duplicate `ride_id`s, `0` invalid dates/timestamps, `0` negative numeric values, `0` casing/whitespace inconsistencies, and `100%` structural reconciliation of `ride_charge + misc_charge = total_fare`.

At the **semantic, physical, and economic layer**, however, the dataset exhibits **severe synthetic-generation defects** that must be explicitly governed and never silently ignored or deleted:
- **Zero correlation** between fare, distance, and duration (`|r| <= 0.013`).
- **`7,559` rides (`15.12%`)** imply physically impossible urban average speeds above `60 km/h` (reaching `299.82 km/h` on a `bike lite`!).
- **All `5,036` cancelled rides** retain fully populated `distance` (1–50 km) and `duration` (10–119 min) values.
- **All `5,036` cancelled rides** store missing `payment_method` as the literal text `"nan"` instead of blank/NULL.
- **`10,671` completed rows (`23.73%` of completed)** serialize `total_fare` with IEEE 754 floating-point precision artifacts (`>2` decimal places).

**No anomalies were deleted.** All defects are preserved with evidence and proposed Phase 1 staging treatments.

## 2. Structural Integrity & Completeness Audit

### 2.1 Missing Values & Literal Null Strings

| Column | Pandas Null Count | Pandas Null % | Raw Empty String `""` | Raw Literal Null Token (`"nan"`, `"null"`, `"NA"`) | Whitespace Padding | Mechanism |
|---|---:|---:|---:|---:|---:|---|
| `services` | 0 | 0.00% | 0 | 0 | 0 | Complete |
| `date` | 0 | 0.00% | 0 | 0 | 0 | Complete |
| `time` | 0 | 0.00% | 0 | 0 | 0 | Complete |
| `ride_status` | 0 | 0.00% | 0 | 0 | 0 | Complete |
| `source` | 0 | 0.00% | 0 | 0 | 0 | Complete |
| `destination` | 0 | 0.00% | 0 | 0 | 0 | Complete |
| `duration` | 0 | 0.00% | 0 | 0 | 0 | Complete (even on cancelled!) |
| `ride_id` | 0 | 0.00% | 0 | 0 | 0 | Complete |
| `distance` | 0 | 0.00% | 0 | 0 | 0 | Complete (even on cancelled!) |
| `ride_charge` | 5,036 | 10.072% | 5,036 | 0 | 0 | Structural null on `cancelled` |
| `misc_charge` | 5,036 | 10.072% | 5,036 | 0 | 0 | Structural null on `cancelled` |
| `total_fare` | 5,036 | 10.072% | 5,036 | 0 | 0 | Structural null on `cancelled` |
| `payment_method` | 5,036 | 10.072% | 0 | **5,036 (`"nan"`)** | 0 | Literal string `"nan"` on `cancelled` |

**Cross-Field Missingness Integrity**:
- Completed rides missing `ride_charge`, `misc_charge`, `total_fare`, or `payment_method`: **`0` / `44,964`**.
- Cancelled rides containing any non-null `ride_charge`, `misc_charge`, `total_fare`, or `payment_method`: **`0` / `5,036`**.
- Cancelled rides containing non-null `distance` and `duration`: **`5,036` / `5,036` (`100.0%`)** — semantic contradiction unless treated strictly as pre-trip quoted estimates.

### 2.2 Duplicates & Identifier Integrity

| Check | Count | Result |
|---|---:|---|
| Exact full-row duplicates | 0 | Pass |
| Duplicate `ride_id` values | 0 | Pass |
| Duplicate rows excluding `ride_id` | 0 | Pass |
| `ride_id` failing `^RD\d{16}$` format | 0 | Pass |

### 2.3 Domain & Category Consistency

- `services`: Exact 5 expected categories (`auto`, `bike`, `bike lite`, `cab economy`, `parcel`), `0` case collisions, `0` unexpected labels.
- `ride_status`: Exact 2 categories (`completed`, `cancelled`), `0` unexpected labels.
- `payment_method`: Exact 4 digital categories (`Amazon Pay`, `GPay`, `Paytm`, `QR scan`) on completed rides, `0` case collisions. **Notable business omission**: `Cash` and `Card` are completely absent despite heavy cash usage in Bangalore auto/bike-taxi mobility.

## 3. Numeric Range, Outlier & Physical Plausibility Audit

### 3.1 Statistical Outliers (IQR & Z-Score)

Because every numeric variable was sampled from a bounded uniform distribution, standard univariate outlier detectors report **zero outliers** — a classic signature of uniform synthetic data rather than heavy-tailed real-world mobility data:

| Numeric Column | Valid N | Negatives | Zeros | Min | Q1 | Median | Q3 | Max | IQR 1.5x Outliers | \|Z\| > 3 Outliers |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `duration` (min) | 50,000 | 0 | 0 | 10.00 | 37.00 | 64.00 | 92.00 | 119.00 | 0 | 0 |
| `distance` (km) | 50,000 | 0 | 0 | 1.00 | 13.26 | 25.46 | 37.86 | 50.00 | 0 | 0 |
| `ride_charge` | 44,964 | 0 | 0 | 50.03 | 283.66 | 520.03 | 759.37 | 999.96 | 0 | 0 |
| `misc_charge` | 44,964 | 0 | 8 | 0.00 | 12.40 | 25.07 | 37.51 | 50.00 | 0 | 0 |
| `total_fare` | 44,964 | 0 | 0 | 50.58 | 308.92 | 544.92 | 785.50 | 1,048.80 | 0 | 0 |

### 3.2 Kinematic / Physical Plausibility (Implied Average Speed)

Computing implied average trip speed `speed_kmh = distance / (duration / 60)` exposes massive bivariate anomalies invisible to univariate checks:

- **Distance vs Duration Pearson `r`**: `0.008928` (statistically uncorrelated).
- **Overall Speed Range**: `0.54 km/h` to **`299.82 km/h`** (median `23.85 km/h`, mean `35.31 km/h`, p95 `113.81 km/h`).
- **Rides exceeding `60 km/h` average urban speed**: **`7,559` rides (`15.12%`)**.
- **Rides exceeding `80 km/h` average urban speed**: **`4,936` rides (`9.87%`)**.
- **Rides exceeding `100 km/h` average urban speed**: **`3,293` rides (`6.59%`)** (including `796` auto-rickshaws and `990` bikes averaging >100 km/h!).
- **Rides below `3 km/h` (walking crawl)**: **`2,297` rides (`4.59%`)**.

| Service | Rides | Median Speed (km/h) | P95 Speed (km/h) | Max Speed (km/h) | > 60 km/h Count (%) | > 100 km/h Count |
|---|---:|---:|---:|---:|---:|---:|
| `auto` | 12,327 | 23.60 | 113.19 | 297.24 | 1,803 (14.63%) | 796 |
| `bike` | 15,128 | 23.81 | 113.28 | 297.12 | 2,304 (15.23%) | 990 |
| `bike lite` | 4,884 | 24.13 | 111.68 | 299.82 | 752 (15.40%) | 320 |
| `cab economy` | 10,202 | 23.98 | 115.46 | 299.10 | 1,591 (15.59%) | 703 |
| `parcel` | 7,459 | 24.06 | 114.36 | 293.82 | 1,109 (14.87%) | 484 |

![Kinematic Speed Plausibility and Distance-Duration Independence](charts/04_kinematic_speed_plausibility.png)

### 3.3 Floating-Point Serialization Artifacts

- `distance`, `ride_charge`, `misc_charge`: `0` rows exceed 2 decimal places.
- `total_fare`: **`10,671` rows** (`23.73%` of completed rides) contain IEEE 754 float drift strings such as `364.34999999999997`, `161.26999999999998`, and `459.69000000000005`.

## 4. Defect Register & Proposed Phase 1 Staging Treatments

| ID | Severity | Defect | Affected Rows | Proposed Treatment (Non-Destructive) |
|---|---|---|---:|---|
| **DQ-001** | Critical | Constant Windows timer-tick microseconds (`49` values across `50,000` rows) | 50,000 | Preserve raw `time` in staging; standardize to `TIME(0)` in warehouse; document synthetic provenance. |
| **DQ-002** | Critical | Complete fare/distance/duration/service decoupling (`r = -0.0047`) | 44,964 | Retain all records; add analytical governance banner prohibiting real-world pricing/elasticity claims. |
| **DQ-003** | High | Kinematically implausible average speeds (`>60 km/h`, max `299.82 km/h`) | 7,559 | Do **not** delete; add boolean quality flag `is_speed_implausible` (`>60 km/h` or `<3 km/h`) in `fact_rides`. |
| **DQ-004** | High | Cancelled rides carry populated `distance` and `duration` | 5,036 | Do **not** delete; label as quoted/pre-cancel telemetry and enforce `ride_status = 'completed'` filter in completed-trip distance/duration KPIs. |
| **DQ-005** | High | Synthetic non-geocodable location suffixes + `4` self-loop trips (`source == destination`, distances 25–47 km) | 50,000 (4 self-loops) | Do **not** invent lat/lon; optionally extract `base_locality` (152 real Bangalore names) as a derived staging attribute while flagging `is_self_loop`. |
| **DQ-006** | Medium | Literal string `"nan"` in `payment_method` on cancelled rows | 5,036 | Coerce literal `"nan"` to `NULL` during ETL; map to surrogate dimension key `"Not Applicable (Cancelled)"`. |
| **DQ-007** | Medium | Flat uniform temporal profile (no peak hours, no DOW seasonality, partial months) | 50,000 | Support calendar/hour slicing technically, with explicit disclosure against seasonal/peak-demand extrapolation. |
| **DQ-008** | Low | IEEE 754 floating-point precision drift in `total_fare` raw strings | 10,671 | Cast to `NUMERIC(10,2)` via `ROUND(..., 2)` in PostgreSQL and assert `ABS(total_fare - (ride_charge + misc_charge)) <= 0.01`. |
