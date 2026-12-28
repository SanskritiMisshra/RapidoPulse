-- RapidoPulse Phase 3: Dimensional Star Schema — Fact Table (analytics.fact_rides)
-- Grain: Exactly 1 row per ride_id (50,000 rows; zero cancelled or anomalous rows dropped).
-- Financial fields strictly use exact NUMERIC(10,2) and BIGINT paise — NEVER FLOAT/DOUBLE PRECISION.

CREATE TABLE IF NOT EXISTS analytics.fact_rides (
    ride_id                         CHAR(18) PRIMARY KEY,
    date_key                        INTEGER NOT NULL REFERENCES analytics.dim_date(date_key),
    time_key                        SMALLINT NOT NULL REFERENCES analytics.dim_time(time_key),
    service_key                     SMALLINT NOT NULL REFERENCES analytics.dim_service(service_key),
    status_key                      SMALLINT NOT NULL REFERENCES analytics.dim_ride_status(status_key),
    payment_method_key              SMALLINT NOT NULL REFERENCES analytics.dim_payment_method(payment_method_key),
    pickup_location_key             INTEGER NOT NULL REFERENCES analytics.dim_location(location_key),
    drop_location_key               INTEGER NOT NULL REFERENCES analytics.dim_location(location_key),
    -- Trip telemetry measures
    distance_km                     NUMERIC(6,2) NOT NULL CHECK (distance_km > 0),
    duration_min                    SMALLINT NOT NULL CHECK (duration_min > 0),
    implied_speed_kmh               NUMERIC(8,2) NOT NULL CHECK (implied_speed_kmh > 0),
    fare_per_km_inr                 NUMERIC(10,2) NULL CHECK (fare_per_km_inr >= 0),
    -- Exact monetary measures (Gross Completed Booking Value in Assumed INR — NOT Rapido net revenue)
    base_ride_charge_inr            NUMERIC(10,2) NULL CHECK (base_ride_charge_inr >= 0),
    misc_charge_inr                 NUMERIC(10,2) NULL CHECK (misc_charge_inr >= 0),
    total_recorded_fare_inr         NUMERIC(10,2) NULL CHECK (total_recorded_fare_inr >= 0),
    base_ride_charge_paise          BIGINT NULL CHECK (base_ride_charge_paise >= 0),
    misc_charge_paise               BIGINT NULL CHECK (misc_charge_paise >= 0),
    total_fare_paise                BIGINT NULL CHECK (total_fare_paise >= 0),
    -- Core analytical indicators
    is_completed                    BOOLEAN NOT NULL,
    is_cancelled                    BOOLEAN NOT NULL,
    is_parcel_service               BOOLEAN NOT NULL,
    -- All 12 non-destructive staging data-quality flags preserved verbatim
    is_speed_implausible            BOOLEAN NOT NULL,
    is_speed_gt_60_kmh              BOOLEAN NOT NULL,
    is_speed_extreme_gt_100_kmh     BOOLEAN NOT NULL,
    is_speed_low_lt_3_kmh           BOOLEAN NOT NULL,
    is_self_loop_raw                BOOLEAN NOT NULL,
    is_self_loop_base_locality      BOOLEAN NOT NULL,
    is_cancelled_with_telemetry     BOOLEAN NOT NULL,
    is_payment_literal_nan          BOOLEAN NOT NULL,
    has_total_fare_float_drift      BOOLEAN NOT NULL,
    is_synthetic_suffix_source      BOOLEAN NOT NULL,
    is_synthetic_suffix_destination BOOLEAN NOT NULL,
    is_fare_per_km_extreme          BOOLEAN NOT NULL,
    -- Audit lineage
    source_file_sha256              CHAR(64) NOT NULL,
    etl_run_id                      UUID NOT NULL REFERENCES audit.etl_runs(run_id),
    loaded_at                       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_fact_status_exclusive CHECK (is_completed = NOT is_cancelled),
    CONSTRAINT chk_fact_financial_integrity CHECK (
        (
            is_completed
            AND base_ride_charge_paise IS NOT NULL
            AND misc_charge_paise IS NOT NULL
            AND total_fare_paise IS NOT NULL
            AND base_ride_charge_paise + misc_charge_paise = total_fare_paise
            AND base_ride_charge_inr = (base_ride_charge_paise / 100.0)::NUMERIC(10,2)
            AND misc_charge_inr = (misc_charge_paise / 100.0)::NUMERIC(10,2)
            AND total_recorded_fare_inr = (total_fare_paise / 100.0)::NUMERIC(10,2)
        )
        OR (
            is_cancelled
            AND base_ride_charge_paise IS NULL
            AND misc_charge_paise IS NULL
            AND total_fare_paise IS NULL
            AND base_ride_charge_inr IS NULL
            AND misc_charge_inr IS NULL
            AND total_recorded_fare_inr IS NULL
        )
    )
);

COMMENT ON TABLE analytics.fact_rides IS 'Central ride-booking fact table (grain: 1 row per ride_id, 50,000 rows). Monetary totals represent Gross Completed Booking Value (Assumed INR), NOT Rapido net revenue. Synthetic dataset — all 12 quality flags preserved non-destructively.';
