# RapidoPulse — Phase 2 PostgreSQL Database Design

**Engine Verified**: PostgreSQL `17.12` (`x86_64-windows`, UTF-8, `scram-sha-256` local auth)  
**Database Name**: `rapidopulse` (owned by `rapidopulse_admin`)  
**Phase Boundary**: Phase 2 implements `raw`, `staging`, `audit`, and RBAC only. `analytics` is provisioned empty and reserved for Phase 3 dimensional modeling; Power BI has not started.

---

## 1. Four-Schema Medallion & Governance Architecture

| Schema | Owner | Purpose | Phase 2 Objects | Mutability Policy |
|---|---|---|---|---|
| `raw` | `rapidopulse_admin` | Faithful verbatim source storage with lineage | `raw.rides_source` (`50,000` rows) | **Append-only / Immutable** (`rapidopulse_etl` has `SELECT, INSERT` only — no `UPDATE`/`DELETE`) |
| `staging` | `rapidopulse_admin` | Cleaned, exact-NUMERIC/paise, quality-flagged 1:1 ride records | `staging.rides_cleaned` (`50,000` rows) | Idempotent SQL upsert (`ON CONFLICT (ride_id) DO UPDATE`) retaining 100% of rows |
| `analytics` | `rapidopulse_admin` | Reserved for Phase 3 Star Schema & BI semantic views | `0` tables (verified empty via `VAL-011`) | Read-only target for `rapidopulse_bi_ro` in Phase 3+ |
| `audit` | `rapidopulse_admin` | ETL execution ledger, rejected-row quarantine, SQL validations & financial controls | `audit.etl_runs`, `audit.raw_rejected_records`, `audit.etl_validation_results`, `audit.financial_reconciliation` | Append-only audit trail (`NO DELETE` for `rapidopulse_etl`) |

---

## 2. Role-Based Access Control (Least-Privilege Matrix)

Default `PUBLIC` privileges are revoked from the `rapidopulse` database, the `public` schema, and all 4 project schemas (`database/roles/02_grant_permissions.sql`).

| Role | `raw` | `staging` | `analytics` | `audit` | Login / Superuser |
|---|---|---|---|---|---|
| `rapidopulse_admin` | Owner (ALL) | Owner (ALL) | Owner (ALL) | Owner (ALL) | `LOGIN`, `NOSUPERUSER`, `NOCREATEDB`, `NOCREATEROLE` |
| `rapidopulse_etl` | `USAGE`, `SELECT`, `INSERT` (**NO UPDATE/DELETE**) | `USAGE`, `SELECT`, `INSERT`, `UPDATE` | `USAGE` (+ future Phase 3 DML via default privileges) | `USAGE`, `SELECT`, `INSERT`, `UPDATE` on `etl_runs` (**NO DELETE**) | `LOGIN`, `NOSUPERUSER` |
| `rapidopulse_bi_ro` | **DENIED** | **DENIED** | `USAGE`, `SELECT` ONLY (incl. future default privileges) | **DENIED** | `LOGIN`, `NOSUPERUSER` |

### Empirical RBAC Verification (`artifacts/rbac_permission_checks.csv`)

All **9** live permission probes passed (`0` failures):
- `RBAC-01`–`RBAC-03`: `rapidopulse_bi_ro` received `InsufficientPrivilege` (`permission denied for schema raw/staging/audit`) when attempting `SELECT`.
- `RBAC-04`: `rapidopulse_bi_ro` received `InsufficientPrivilege` when attempting `CREATE TABLE` in `analytics`.
- `RBAC-05`: `rapidopulse_bi_ro` verified `USAGE` on `analytics`.
- `RBAC-06`–`RBAC-08`: `rapidopulse_etl` received `InsufficientPrivilege` when attempting `DELETE`/`UPDATE` on `raw.rides_source` or `DELETE` on `audit.etl_runs`.
- `RBAC-09`: `rapidopulse_etl` confirmed `SELECT` + operational ETL access on `raw` and `staging`.

---

## 3. ETL Architecture, Restartability & Error Recovery

1. **Pre-Flight Checksum Gate**: Before reading `data/raw/primary/rides_data.csv`, `rapidopulse.db.etl.ingest_raw_csv` verifies the file's SHA-256 (`3e544687a007a46d0ed9f1d2b2916ecadca99e65088c8c6f4d895e1302e4a777`) against the Phase 0 manifest.
2. **Audit-First Run Registration**: Inserts an `audit.etl_runs` row with `status = 'RUNNING'` and commits immediately so even a crash or connection drop leaves an identifiable record.
3. **Quarantine-Safe High-Speed `COPY`**: Streams rows into a session `TEMP TABLE` via PostgreSQL `COPY ... FROM STDIN`. Any structurally malformed CSV row (wrong column count, invalid `ride_id`, missing date/time) is routed to `audit.raw_rejected_records` — never silently discarded.
4. **Idempotent Raw Insert**: `INSERT INTO raw.rides_source ... ON CONFLICT (ride_id) DO NOTHING` guarantees restartability without ever modifying previously landed raw rows (`0` inserted, `0` updated on re-run).
5. **Idempotent Set-Based Staging Transformation** (`database/etl/transform_raw_to_staging.sql`):
   - Computes exact integer paise (`ROUND(TRIM(col)::NUMERIC * 100)::BIGINT`) and exact `NUMERIC(10,2)` INR amounts — **zero `FLOAT`/`DOUBLE PRECISION` columns**.
   - Normalizes raw literal `"nan"` in `payment_method` to `'Not Applicable (Cancelled)'` in staging while leaving `raw.rides_source` untouched.
   - Derives `service_line`, `source_base_locality`, `destination_base_locality`, `base_od_corridor`, and all 12 non-destructive boolean quality flags.
   - Enforces table-level `CHECK` constraints guaranteeing completed-vs-cancelled fare hygiene and exact `ride_charge_paise + misc_charge_paise = total_fare_paise` on every row.
   - Uses conditional `ON CONFLICT (ride_id) DO UPDATE ... WHERE (...) IS DISTINCT FROM (...)`, yielding `0` inserted and `0` updated on idempotent restarts.
6. **Failure Logging**: Any exception rolls back the data transaction and updates `audit.etl_runs` with `status = 'FAILED'` and full `error_detail` (verified by automated pytest test `test_etl_audit_captures_failed_run_and_malformed_row_quarantine`).

---

## 4. Storage Footprint Summary

| Object | Heap Size | Indexes Size | Total Size |
|---|---:|---:|---:|
| `raw.rides_source` (`50,000` rows) | 13.48 MB (`14,139,392` B) | 3.52 MB (`3,686,400` B) | 17.03 MB |
| `staging.rides_cleaned` (`50,000` rows) | 22.48 MB (`23,576,576` B) | 8.82 MB (`9,248,768` B) | 31.34 MB |
| `audit.*` (4 tables) | 8 KB | 56 KB | 96 KB |
