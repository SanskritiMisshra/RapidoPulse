-- RapidoPulse Phase 2: Four-Schema Database Architecture
-- raw: immutable source data
-- staging: cleaned, standardized, quality-flagged ride records
-- analytics: reserved for Phase 3 dimensional modeling (star schema) & Power BI views
-- audit: ETL run logs, rejected records, validation & financial reconciliation results

CREATE SCHEMA IF NOT EXISTS raw AUTHORIZATION rapidopulse_admin;
CREATE SCHEMA IF NOT EXISTS staging AUTHORIZATION rapidopulse_admin;
CREATE SCHEMA IF NOT EXISTS analytics AUTHORIZATION rapidopulse_admin;
CREATE SCHEMA IF NOT EXISTS audit AUTHORIZATION rapidopulse_admin;

COMMENT ON SCHEMA raw IS 'Immutable source records ingested verbatim from rides_data.csv with lineage metadata.';
COMMENT ON SCHEMA staging IS 'Cleaned, typed (exact NUMERIC/paise), and non-destructively quality-flagged ride records.';
COMMENT ON SCHEMA analytics IS 'Reserved for Phase 3 dimensional star schema and BI reporting views (empty in Phase 2).';
COMMENT ON SCHEMA audit IS 'ETL execution history, rejected-row quarantine, SQL validation checks, and financial reconciliation logs.';
