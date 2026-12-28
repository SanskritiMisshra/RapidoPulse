-- RapidoPulse Phase 2: Audit Schema Tables
-- Tracks ETL runs, rejected rows, data-quality validation checks, and exact-paise reconciliation.

CREATE TABLE IF NOT EXISTS audit.etl_runs (
    run_id              UUID PRIMARY KEY,
    pipeline_name       VARCHAR(64) NOT NULL,
    stage               VARCHAR(32) NOT NULL,
    started_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ended_at            TIMESTAMPTZ NULL,
    duration_ms         NUMERIC(12,2) NULL CHECK (duration_ms >= 0),
    source_file_name    VARCHAR(255) NOT NULL,
    source_file_sha256  CHAR(64) NOT NULL,
    rows_read           INTEGER NOT NULL DEFAULT 0 CHECK (rows_read >= 0),
    rows_inserted       INTEGER NOT NULL DEFAULT 0 CHECK (rows_inserted >= 0),
    rows_updated        INTEGER NOT NULL DEFAULT 0 CHECK (rows_updated >= 0),
    rows_rejected       INTEGER NOT NULL DEFAULT 0 CHECK (rows_rejected >= 0),
    status              VARCHAR(24) NOT NULL CHECK (status IN ('RUNNING', 'SUCCESS', 'FAILED')),
    error_detail        TEXT NULL,
    metadata_json       JSONB NOT NULL DEFAULT '{}'::JSONB
);

CREATE TABLE IF NOT EXISTS audit.raw_rejected_records (
    rejection_id        BIGSERIAL PRIMARY KEY,
    run_id              UUID NOT NULL REFERENCES audit.etl_runs(run_id),
    rejected_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source_file_name    VARCHAR(255) NOT NULL,
    source_line_number  INTEGER NOT NULL CHECK (source_line_number >= 1),
    raw_payload         TEXT NOT NULL,
    rejection_reason    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit.etl_validation_results (
    validation_id       BIGSERIAL PRIMARY KEY,
    run_id              UUID NOT NULL REFERENCES audit.etl_runs(run_id),
    checked_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    check_code          VARCHAR(32) NOT NULL,
    check_name          VARCHAR(128) NOT NULL,
    severity            VARCHAR(16) NOT NULL CHECK (severity IN ('CRITICAL', 'HIGH', 'MEDIUM', 'INFO')),
    status              VARCHAR(16) NOT NULL CHECK (status IN ('PASS', 'FAIL', 'WARNING')),
    expected_value      TEXT NOT NULL,
    actual_value        TEXT NOT NULL,
    details             TEXT NULL
);

CREATE TABLE IF NOT EXISTS audit.financial_reconciliation (
    reconciliation_id   BIGSERIAL PRIMARY KEY,
    run_id              UUID NOT NULL REFERENCES audit.etl_runs(run_id),
    reconciled_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    control_code        VARCHAR(32) NOT NULL,
    control_name        VARCHAR(128) NOT NULL,
    lhs_paise           BIGINT NOT NULL,
    rhs_paise           BIGINT NOT NULL,
    diff_paise          BIGINT NOT NULL,
    lhs_inr             NUMERIC(14,2) NOT NULL,
    rhs_inr             NUMERIC(14,2) NOT NULL,
    status              VARCHAR(16) NOT NULL CHECK (status IN ('PASS', 'FAIL')),
    notes               TEXT NULL
);

COMMENT ON TABLE audit.etl_runs IS 'Execution ledger for every raw ingestion and staging transformation run.';
COMMENT ON TABLE audit.raw_rejected_records IS 'Quarantine table capturing malformed CSV rows so no records are silently dropped.';
COMMENT ON TABLE audit.etl_validation_results IS 'SQL data quality and domain validation check outcomes per ETL run.';
COMMENT ON TABLE audit.financial_reconciliation IS 'Exact integer-paise financial reconciliation audit trail (Gross Completed Booking Value — NOT Rapido net revenue).';
