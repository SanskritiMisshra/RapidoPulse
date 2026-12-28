# RapidoPulse — Phase 2 Independent PostgreSQL Reconciliation Report

**SQL Scripts Executed**:
- [`database/validation/01_row_and_integrity_checks.sql`](../../database/validation/01_row_and_integrity_checks.sql)
- [`database/validation/02_financial_reconciliation.sql`](../../database/validation/02_financial_reconciliation.sql)

**Machine-Readable Audit Exports**:
- [`artifacts/sql_financial_reconciliation.csv`](artifacts/sql_financial_reconciliation.csv)
- [`artifacts/sql_validation_checks.csv`](artifacts/sql_validation_checks.csv)
- [`artifacts/phase2_postgres_audit.json`](artifacts/phase2_postgres_audit.json)

---

## 1. Exact Integer-Paise Financial Reconciliation (9 Controls — All PASS)

All monetary controls were computed **independently inside PostgreSQL** from `raw.rides_source` and `staging.rides_cleaned` using exact `BIGINT` paise (`1 INR = 100 paise`) and `NUMERIC(14,2)` — without assuming Phase 1 results were correct.

| Control | Description | LHS (Paise) | RHS (Paise) | Diff (Paise) | Reconciled INR (Assumed) | Status |
|---|---|---:|---:|---:|---:|---|
| **FIN-001** | Raw source `total_fare` vs Staging all-booking `total_fare` | `2,461,298,305` | `2,461,298,305` | `0` | `INR 24,612,983.05` | **PASS** |
| **FIN-002** | Staging `ride_charge` (`2,349,048,878`) + `misc_charge` (`112,249,427`) vs Completed `total_fare` | `2,461,298,305` | `2,461,298,305` | `0` | `INR 24,612,983.05` | **PASS** |
| **FIN-003** | All-booking recorded fare vs Completed-only gross booking value | `2,461,298,305` | `2,461,298,305` | `0` | `INR 24,612,983.05` | **PASS** |
| **FIN-004** | Cancelled-booking recorded fare equals zero paise | `0` | `0` | `0` | `INR 0.00` | **PASS** |
| **FIN-005** | Passenger Mobility (`2,092,646,890`) + Parcel Logistics (`368,651,415`) vs Overall | `2,461,298,305` | `2,461,298,305` | `0` | `INR 24,612,983.05` | **PASS** |
| **FIN-006** | Sum of 5 Service Categories vs Completed Gross Booking Value | `2,461,298,305` | `2,461,298,305` | `0` | `INR 24,612,983.05` | **PASS** |
| **FIN-007** | Sum of 4 Digital Payment Rails vs Completed Gross Booking Value | `2,461,298,305` | `2,461,298,305` | `0` | `INR 24,612,983.05` | **PASS** |
| **FIN-008** | Sum of 3 Calendar Months vs Completed Gross Booking Value | `2,461,298,305` | `2,461,298,305` | `0` | `INR 24,612,983.05` | **PASS** |
| **FIN-009** | `NUMERIC(10,2)` `total_fare_inr` vs `BIGINT` `total_fare_paise` parity | `2,461,298,305` | `2,461,298,305` | `0` | `INR 24,612,983.05` | **PASS** |

> **Governance Reminder**: `INR 24,612,983.05` represents **Gross Completed Booking Value (Assumed INR)** — never Rapido net revenue.

---

## 2. Independent Cross-Check: PostgreSQL vs Phase 1 Python Outputs

| Verification Metric | Phase 1 Python | Phase 2 PostgreSQL | Variance | Assessment |
|---|---:|---:|---:|---|
| Total Rows (`raw` & `staging`) | `50,000` | `50,000` | `0` | Exact match |
| Completed / Cancelled Bookings | `44,964` / `5,036` | `44,964` / `5,036` | `0` | Exact match |
| Date Window & Distinct Dates | `2024-06-17`..`2024-08-16` (`61`) | `2024-06-17`..`2024-08-16` (`61`) | `0` | Exact match |
| Completed Gross Booking Value (Paise) | `2,461,298,305` | `2,461,298,305` | `0` | Exact match |
| Base Ride Charge / Misc Charge (Paise) | `2,349,048,878` / `112,249,427` | `2,349,048,878` / `112,249,427` | `0` | Exact match |
| Passenger / Parcel Gross Value (Paise) | `2,092,646,890` / `368,651,415` | `2,092,646,890` / `368,651,415` | `0` | Exact match |
| Derived Base Localities (Source / Dest) | `152` / `152` | `152` / `152` | `0` | Exact match |
| Speed `> 60 km/h` / `> 100 km/h` | `7,559` / `3,293` | `7,559` / `3,293` | `0` | Exact match |
| Speed `< 3 km/h` (Exact Decimal vs Float64) | `2,297` (float64) | **`2,296`** (exact decimal) | **`-1` row** | **Precision improvement explained below** |
| Raw Self-Loops / Base Intra-Area | `4` / `340` | `4` / `340` | `0` | Exact match |
| Cancelled Telemetry / Raw Literal `"nan"` | `5,036` / `5,036` | `5,036` / `5,036` | `0` | Exact match |
| Raw `total_fare` IEEE 754 Float Drift Rows | `10,671` | `10,671` | `0` | Exact match |

### Explaining the 1-Row Exact Decimal Improvement on `< 3 km/h` (`2,296` vs `2,297`)
One booking in `rides_data.csv` has an exact mathematical speed of **`3.000000... km/h`** (where `distance_km * 60 = duration_min * 3`). Under IEEE 754 `float64` division in Python (`distance / (duration / 60.0)`), repeating decimal `duration / 60.0` evaluates slightly above its exact value, causing the quotient to fall to `2.9999999999999996 < 3.0`. PostgreSQL's exact decimal cross-multiplication (`distance_km * 60.0 < duration_min::NUMERIC * 3.0`) correctly classifies that boundary row as **`= 3.0 km/h`** (not `< 3.0 km/h`), proving the practical superiority of exact `NUMERIC` arithmetic in the database layer.

---

## 3. Row, Domain, Integrity & Quality-Flag SQL Validation Results (`12` Checks)

- **`11` PASS**: `VAL-001` through `VAL-011` (exact 50,000 raw & staging counts, 0 missing anti-join rows, 50,000 unique `ride_id`, 0 invalid categories, raw `"nan"` preserved while staging normalized, 0 `FLOAT`/`DOUBLE PRECISION` columns, 0 mismatches across all quality-flag rules, exact 152 derived base localities, and `analytics` schema verified empty).
- **`0` FAIL**.
- **`1` WARNING** (`VAL-012`): Expected governance warning surfacing the non-destructive synthetic anomaly counters retained in `staging.rides_cleaned`.
