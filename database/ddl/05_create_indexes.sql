-- RapidoPulse Phase 2: Targeted, Query-Justified Indexes
-- Applied after pre-index benchmarking to measure actual EXPLAIN (ANALYZE, BUFFERS) impact.
-- Avoids indiscriminate indexing on low-selectivity boolean flags or unused columns.

-- 1. Supports date-range filtering, partial-month exclusion, and completed-ride daily trends
CREATE INDEX IF NOT EXISTS idx_staging_rides_date_status
    ON staging.rides_cleaned (ride_date, ride_status);

-- 2. Supports service category & service-line aggregations (Passenger Mobility vs Parcel Logistics)
CREATE INDEX IF NOT EXISTS idx_staging_rides_service_status
    ON staging.rides_cleaned (services, ride_status)
    INCLUDE (total_fare_paise, distance_km, duration_min);

-- 3. Supports derived base locality and OD corridor lookups without scanning full text rows
CREATE INDEX IF NOT EXISTS idx_staging_rides_base_localities
    ON staging.rides_cleaned (source_base_locality, destination_base_locality);

-- 4. Partial index for completed digital payment channel aggregations (excludes 5,036 cancelled rows)
CREATE INDEX IF NOT EXISTS idx_staging_rides_payment_completed
    ON staging.rides_cleaned (payment_method_clean)
    INCLUDE (total_fare_paise)
    WHERE is_completed;

-- 5. Compact partial index for operational speed-anomaly monitoring (19.71% flagged subset)
CREATE INDEX IF NOT EXISTS idx_staging_rides_speed_anomaly
    ON staging.rides_cleaned (services, implied_speed_kmh)
    WHERE is_speed_implausible;

-- 6. Audit run lookup index
CREATE INDEX IF NOT EXISTS idx_audit_etl_runs_started_at
    ON audit.etl_runs (started_at DESC);
