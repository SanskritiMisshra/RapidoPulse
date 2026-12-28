-- RapidoPulse Phase 3: Justified Star Schema Indexes (analytics schema)
-- Applied after pre-index benchmarking to verify actual EXPLAIN (ANALYZE, BUFFERS) impact.

-- 1. Date + completion composite covering index for monthly/daily gross booking value queries
CREATE INDEX IF NOT EXISTS idx_fact_rides_date_status
    ON analytics.fact_rides (date_key, status_key)
    INCLUDE (service_key, total_fare_paise, base_ride_charge_paise, misc_charge_paise);

-- 2. Service + completion covering index for service-line & service-category BI visuals
CREATE INDEX IF NOT EXISTS idx_fact_rides_service_status
    ON analytics.fact_rides (service_key, status_key)
    INCLUDE (total_fare_paise, distance_km, duration_min, is_speed_gt_60_kmh);

-- 3. Partial covering index for completed payment-channel breakdowns
CREATE INDEX IF NOT EXISTS idx_fact_rides_payment_completed
    ON analytics.fact_rides (payment_method_key)
    INCLUDE (total_fare_paise)
    WHERE is_completed;

-- 4. Role-playing pickup & drop locality join indexes
CREATE INDEX IF NOT EXISTS idx_fact_rides_pickup_loc
    ON analytics.fact_rides (pickup_location_key)
    INCLUDE (total_fare_paise, is_completed);

CREATE INDEX IF NOT EXISTS idx_fact_rides_drop_loc
    ON analytics.fact_rides (drop_location_key)
    INCLUDE (is_completed);

-- 5. Time dimension join index for hourly distributions
CREATE INDEX IF NOT EXISTS idx_fact_rides_time_key
    ON analytics.fact_rides (time_key)
    INCLUDE (service_key, is_completed, total_fare_paise);

-- 6. Compact partial index for operational speed-anomaly monitoring
CREATE INDEX IF NOT EXISTS idx_fact_rides_speed_anomaly
    ON analytics.fact_rides (service_key, implied_speed_kmh)
    WHERE is_speed_implausible;

-- 7. Derived base-locality lookup index on dim_location
CREATE INDEX IF NOT EXISTS idx_dim_location_base_locality
    ON analytics.dim_location (derived_base_locality);
