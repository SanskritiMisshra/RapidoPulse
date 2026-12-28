-- RapidoPulse Phase 3: Star Schema Representative BI Benchmark Queries
-- Executed with EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) before and after targeted analytics indexing.

-- AQ1: Complete-month (July 2024) completed gross booking value by service category
SELECT
    s.display_name,
    COUNT(*) AS completed_rides,
    SUM(f.total_fare_paise) / 100.0 AS gross_booking_value_inr
FROM analytics.fact_rides f
INNER JOIN analytics.dim_date d ON d.date_key = f.date_key
INNER JOIN analytics.dim_service s ON s.service_key = f.service_key
INNER JOIN analytics.dim_ride_status st ON st.status_key = f.status_key
WHERE d.is_complete_month = TRUE
  AND st.is_completed = TRUE
GROUP BY s.display_name
ORDER BY gross_booking_value_inr DESC;

-- AQ2: Single service-category KPI slice (Bike, completed — covering index target)
SELECT
    s.display_name,
    COUNT(*) AS completed_rides,
    SUM(f.total_fare_paise) / 100.0 AS gross_fare_inr,
    ROUND(AVG(f.distance_km), 2) AS avg_dist_km,
    ROUND(AVG(f.duration_min), 2) AS avg_dur_min
FROM analytics.fact_rides f
INNER JOIN analytics.dim_service s ON s.service_key = f.service_key
INNER JOIN analytics.dim_ride_status st ON st.status_key = f.status_key
WHERE s.original_service_name = 'bike'
  AND st.original_status = 'completed'
GROUP BY s.display_name;

-- AQ3: Payment rail completed gross booking value (Paytm — partial covering index target)
SELECT
    p.payment_method_clean,
    COUNT(*) AS completed_rides,
    SUM(f.total_fare_paise) / 100.0 AS gross_fare_inr
FROM analytics.fact_rides f
INNER JOIN analytics.dim_payment_method p ON p.payment_method_key = f.payment_method_key
WHERE f.is_completed = TRUE
  AND p.payment_method_clean = 'Paytm'
GROUP BY p.payment_method_clean;

-- AQ4: Derived base pickup locality lookup (Kothanur — dim_location + pickup FK index)
SELECT
    l.derived_base_locality,
    COUNT(*) AS pickup_rides,
    SUM(f.total_fare_paise) FILTER (WHERE f.is_completed) / 100.0 AS gross_fare_inr
FROM analytics.fact_rides f
INNER JOIN analytics.dim_location l ON l.location_key = f.pickup_location_key
WHERE l.derived_base_locality = 'Kothanur'
GROUP BY l.derived_base_locality;

-- AQ5: Operational speed-anomaly slice (Bike implausible speeds — compact partial index)
SELECT
    s.display_name,
    COUNT(*) AS anomalous_rides,
    ROUND(AVG(f.implied_speed_kmh), 2) AS avg_speed_kmh,
    MAX(f.implied_speed_kmh) AS max_speed_kmh
FROM analytics.fact_rides f
INNER JOIN analytics.dim_service s ON s.service_key = f.service_key
WHERE f.is_speed_implausible = TRUE
  AND s.original_service_name = 'bike'
GROUP BY s.display_name;

-- AQ6: Executive hourly distribution via star schema view (full-table baseline)
SELECT * FROM analytics.vw_hourly_ride_distribution;
