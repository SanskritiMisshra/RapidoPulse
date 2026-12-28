-- RapidoPulse Phase 2: Staging Layer Table
-- One row per ride_id (all 50,000 rows retained via non-destructive quality flags).
-- Financial fields strictly use exact BIGINT paise and NUMERIC(10,2) — NEVER FLOAT/DOUBLE PRECISION.

CREATE TABLE IF NOT EXISTS staging.rides_cleaned (
    ride_id                         CHAR(18) PRIMARY KEY REFERENCES raw.rides_source(ride_id),
    services                        VARCHAR(32) NOT NULL
                                        CHECK (services IN ('bike', 'bike lite', 'cab economy', 'auto', 'parcel')),
    service_line                    VARCHAR(32) NOT NULL
                                        CHECK (service_line IN ('Passenger Mobility', 'Parcel Logistics')),
    is_parcel_service               BOOLEAN NOT NULL,
    ride_date                       DATE NOT NULL,
    ride_time                       TIME(0) NOT NULL,
    ride_time_raw                   TEXT NOT NULL,
    ride_timestamp                  TIMESTAMP(0) NOT NULL,
    year_month                      CHAR(7) NOT NULL,
    is_complete_calendar_month      BOOLEAN NOT NULL,
    day_of_week                     VARCHAR(16) NOT NULL,
    day_of_week_num                 SMALLINT NOT NULL CHECK (day_of_week_num BETWEEN 0 AND 6),
    is_weekend                      BOOLEAN NOT NULL,
    hour_24                         SMALLINT NOT NULL CHECK (hour_24 BETWEEN 0 AND 23),
    day_part                        VARCHAR(32) NOT NULL,
    ride_status                     VARCHAR(16) NOT NULL
                                        CHECK (ride_status IN ('completed', 'cancelled')),
    is_completed                    BOOLEAN NOT NULL,
    is_cancelled                    BOOLEAN NOT NULL,
    source_raw                      VARCHAR(128) NOT NULL,
    destination_raw                 VARCHAR(128) NOT NULL,
    source_base_locality            VARCHAR(128) NOT NULL,
    source_suffix                   VARCHAR(64) NOT NULL,
    destination_base_locality       VARCHAR(128) NOT NULL,
    destination_suffix              VARCHAR(64) NOT NULL,
    base_od_corridor                VARCHAR(264) NOT NULL,
    duration_min                    SMALLINT NOT NULL CHECK (duration_min > 0),
    distance_km                     NUMERIC(6,2) NOT NULL CHECK (distance_km > 0),
    ride_charge_paise               BIGINT NULL CHECK (ride_charge_paise >= 0),
    misc_charge_paise               BIGINT NULL CHECK (misc_charge_paise >= 0),
    total_fare_paise                BIGINT NULL CHECK (total_fare_paise >= 0),
    ride_charge_inr                 NUMERIC(10,2) NULL CHECK (ride_charge_inr >= 0),
    misc_charge_inr                 NUMERIC(10,2) NULL CHECK (misc_charge_inr >= 0),
    total_fare_inr                  NUMERIC(10,2) NULL CHECK (total_fare_inr >= 0),
    payment_method_raw              TEXT NOT NULL,
    payment_method_clean            VARCHAR(40) NOT NULL
                                        CHECK (payment_method_clean IN (
                                            'Paytm', 'GPay', 'Amazon Pay', 'QR scan',
                                            'Not Applicable (Cancelled)'
                                        )),
    implied_speed_kmh               NUMERIC(8,2) NOT NULL CHECK (implied_speed_kmh > 0),
    fare_per_km_inr                 NUMERIC(10,2) NULL CHECK (fare_per_km_inr >= 0),
    -- Non-destructive data quality flags (zero records dropped)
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
    -- Lineage metadata
    source_file_sha256              CHAR(64) NOT NULL,
    etl_run_id                      UUID NOT NULL REFERENCES audit.etl_runs(run_id),
    transformed_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    -- Strict cross-field financial & status integrity constraints
    CONSTRAINT chk_status_flags CHECK (is_completed = NOT is_cancelled),
    CONSTRAINT chk_completed_vs_cancelled_fares CHECK (
        (
            is_completed
            AND ride_charge_paise IS NOT NULL
            AND misc_charge_paise IS NOT NULL
            AND total_fare_paise IS NOT NULL
            AND ride_charge_paise + misc_charge_paise = total_fare_paise
            AND ride_charge_inr = (ride_charge_paise / 100.0)::NUMERIC(10,2)
            AND misc_charge_inr = (misc_charge_paise / 100.0)::NUMERIC(10,2)
            AND total_fare_inr = (total_fare_paise / 100.0)::NUMERIC(10,2)
            AND payment_method_clean <> 'Not Applicable (Cancelled)'
        )
        OR (
            is_cancelled
            AND ride_charge_paise IS NULL
            AND misc_charge_paise IS NULL
            AND total_fare_paise IS NULL
            AND ride_charge_inr IS NULL
            AND misc_charge_inr IS NULL
            AND total_fare_inr IS NULL
            AND payment_method_clean = 'Not Applicable (Cancelled)'
        )
    )
);

COMMENT ON TABLE staging.rides_cleaned IS 'Standardized, exact-NUMERIC/paise, non-destructively quality-flagged ride records (50,000 rows). Gross Completed Booking Value (Assumed INR) — NOT Rapido net revenue.';
