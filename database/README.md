# RapidoPulse — PostgreSQL Database Setup & Execution Guide (Phase 2)

## Prerequisites

- **PostgreSQL 17.x** installed locally (verified with PostgreSQL `17.12` at `D:\PostgreSQL\17\pgsql\bin`).
- **Python 3.11+** with `psycopg[binary]` and `python-dotenv` installed (`pip install -r requirements.txt`).
- Phase 0 immutable source file (`data/raw/primary/rides_data.csv`) and SHA-256 manifest (`reports/phase_0/artifacts/raw_integrity_manifest.json`) present.

## Environment Configuration (Zero Committed Credentials)

1. Review [`.env.example`](../.env.example).
2. Create a local gitignored `.env` at `D:\RapidoPulse\.env` (or let `rapidopulse.db.run_phase2` auto-generate strong random local passwords into `.env`).
3. **Never** commit `.env`, `.pgdata/`, or `*.log` files.

## Reproducible End-to-End Execution

```powershell
$env:PYTHONPATH = "D:\RapidoPulse\src"

# Provision PostgreSQL 17 cluster, 4 schemas, 3 least-privilege roles,
# run initial + restartability ETL, execute SQL validations & reconciliation,
# run RBAC checks, and run pre- vs post-index benchmarks:
python -m rapidopulse.db.run_phase2

# Run full automated test suite (Phase 0 + Phase 1 + Phase 2):
python -m pytest
```

## Directory Layout

- `database/roles/01_create_roles.sql` — Creates `rapidopulse_admin`, `rapidopulse_etl`, `rapidopulse_bi_ro`.
- `database/roles/02_grant_permissions.sql` — Enforces least-privilege schema/table grants and revokes `PUBLIC`.
- `database/ddl/01_create_schemas.sql` — Creates `raw`, `staging`, `analytics`, `audit`.
- `database/ddl/02_create_audit_tables.sql` — Audit ledger, rejected-row quarantine, validation & reconciliation tables.
- `database/ddl/03_create_raw_tables.sql` — Immutable `raw.rides_source` verbatim text mirror.
- `database/ddl/04_create_staging_tables.sql` — Typed, exact-NUMERIC/paise, quality-flagged `staging.rides_cleaned`.
- `database/ddl/05_create_indexes.sql` — Five query-justified staging indexes + audit lookup index.
- `database/etl/transform_raw_to_staging.sql` — Idempotent set-based SQL transformation (`raw` -> `staging`).
- `database/validation/` — Independent SQL integrity checks, exact-paise financial reconciliation, and benchmark queries.
