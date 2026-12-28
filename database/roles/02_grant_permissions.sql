-- RapidoPulse Phase 2: Least-Privilege Permission Grants
-- Principle: Revoke all default PUBLIC access; BI read-only role can ONLY read analytics.

REVOKE ALL ON DATABASE rapidopulse FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON SCHEMA raw FROM PUBLIC;
REVOKE ALL ON SCHEMA staging FROM PUBLIC;
REVOKE ALL ON SCHEMA analytics FROM PUBLIC;
REVOKE ALL ON SCHEMA audit FROM PUBLIC;

-- 1. rapidopulse_admin: schema & object owner within rapidopulse database
GRANT ALL PRIVILEGES ON DATABASE rapidopulse TO rapidopulse_admin;
GRANT ALL PRIVILEGES ON SCHEMA raw, staging, analytics, audit TO rapidopulse_admin;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA raw, staging, analytics, audit TO rapidopulse_admin;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA raw, staging, analytics, audit TO rapidopulse_admin;

-- 2. rapidopulse_etl: operational ETL writer (append-only on raw, upsert on staging, log to audit)
GRANT CONNECT, TEMPORARY ON DATABASE rapidopulse TO rapidopulse_etl;
GRANT USAGE ON SCHEMA raw, staging, analytics, audit TO rapidopulse_etl;

-- Raw layer: SELECT + INSERT only (NO UPDATE, NO DELETE, NO TRUNCATE to protect raw immutability)
REVOKE ALL ON ALL TABLES IN SCHEMA raw FROM rapidopulse_etl;
GRANT SELECT, INSERT ON raw.rides_source TO rapidopulse_etl;

-- Staging layer: controlled idempotent refresh (SELECT, INSERT, UPDATE)
REVOKE ALL ON ALL TABLES IN SCHEMA staging FROM rapidopulse_etl;
GRANT SELECT, INSERT, UPDATE ON staging.rides_cleaned TO rapidopulse_etl;

-- Audit layer: record runs, validations, reconciliations, and rejected rows (NO DELETE/TRUNCATE)
REVOKE ALL ON ALL TABLES IN SCHEMA audit FROM rapidopulse_etl;
GRANT SELECT, INSERT, UPDATE ON audit.etl_runs TO rapidopulse_etl;
GRANT SELECT, INSERT ON audit.etl_validation_results TO rapidopulse_etl;
GRANT SELECT, INSERT ON audit.financial_reconciliation TO rapidopulse_etl;
GRANT SELECT, INSERT ON audit.raw_rejected_records TO rapidopulse_etl;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA audit TO rapidopulse_etl;

-- Analytics schema reserved for Phase 3 (ETL will load in Phase 3; read/write granted on future objects as needed)
ALTER DEFAULT PRIVILEGES FOR ROLE rapidopulse_admin IN SCHEMA analytics
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO rapidopulse_etl;

-- 3. rapidopulse_bi_ro: STRICTLY read-only on analytics schema ONLY
-- Explicitly denied access to raw, staging, and audit schemas and all write operations.
GRANT CONNECT ON DATABASE rapidopulse TO rapidopulse_bi_ro;
REVOKE ALL ON SCHEMA raw, staging, audit FROM rapidopulse_bi_ro;
REVOKE ALL ON ALL TABLES IN SCHEMA raw, staging, audit FROM rapidopulse_bi_ro;

GRANT USAGE ON SCHEMA analytics TO rapidopulse_bi_ro;
GRANT SELECT ON ALL TABLES IN SCHEMA analytics TO rapidopulse_bi_ro;
ALTER DEFAULT PRIVILEGES FOR ROLE rapidopulse_admin IN SCHEMA analytics
    GRANT SELECT ON TABLES TO rapidopulse_bi_ro;
ALTER DEFAULT PRIVILEGES FOR ROLE rapidopulse_etl IN SCHEMA analytics
    GRANT SELECT ON TABLES TO rapidopulse_bi_ro;
