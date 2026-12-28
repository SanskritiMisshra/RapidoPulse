-- RapidoPulse Phase 2: Raw Layer Table
-- Faithful, immutable verbatim representation of data/raw/primary/rides_data.csv.
-- All 13 original source columns are preserved as untouched TEXT alongside lineage metadata.

CREATE TABLE IF NOT EXISTS raw.rides_source (
    ride_id             TEXT PRIMARY KEY CHECK (ride_id ~ '^RD[0-9]{16}$'),
    services            TEXT NOT NULL,
    date                TEXT NOT NULL,
    time                TEXT NOT NULL,
    ride_status         TEXT NOT NULL,
    source              TEXT NOT NULL,
    destination         TEXT NOT NULL,
    duration            TEXT NOT NULL,
    distance            TEXT NOT NULL,
    ride_charge         TEXT NOT NULL,
    misc_charge         TEXT NOT NULL,
    total_fare          TEXT NOT NULL,
    payment_method      TEXT NOT NULL,
    source_row_number   INTEGER NOT NULL UNIQUE CHECK (source_row_number >= 1),
    source_file_name    VARCHAR(255) NOT NULL,
    source_file_sha256  CHAR(64) NOT NULL,
    ingested_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    etl_run_id          UUID NOT NULL REFERENCES audit.etl_runs(run_id)
);

COMMENT ON TABLE raw.rides_source IS 'Immutable verbatim source records from Bangalore Rapido Ride Services Dataset (MIT License, synthetic).';
COMMENT ON COLUMN raw.rides_source.total_fare IS 'Verbatim CSV string preserving raw IEEE 754 drift (e.g., 364.34999999999997) and empty strings for cancelled rides.';
COMMENT ON COLUMN raw.rides_source.payment_method IS 'Verbatim CSV string preserving literal "nan" on cancelled rides.';
