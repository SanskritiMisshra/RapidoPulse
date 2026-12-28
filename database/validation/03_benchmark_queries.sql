-- RapidoPulse Phase 2: Analytical Benchmark Query Set
-- Executed with EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) before and after targeted indexing.

-- Q1: Date-range completed KPI summary (July 2024 complete calendar month)
SELECT
    ride_date,
    COUNT(*) AS completed_rides,
    SUM(total_fare_paise) / 100.0 AS gross_booking_value_inr
FROM staging.rides_cleaned
WHERE ride_date BETWEEN DATE '2024-07-01' AND DATE '2024-07-31'
  AND ride_status = 'completed'
GROUP BY ride_date
ORDER BY ride_date;

-- Q2: Service performance rollup (completed rides, covered by INCLUDE index)
SELECT
    services,
    COUNT(*) AS completed_rides,
    SUM(total_fare_paise) / 100.0 AS gross_fare_inr,
    ROUND(AVG(distance_km), 2) AS avg_dist_km,
    ROUND(AVG(duration_min), 2) AS avg_dur_min
FROM staging.rides_cleaned
WHERE services = 'bike'
  AND ride_status = 'completed'
GROUP BY services;

-- Q3: Derived base locality corridor lookup
SELECT
    source_base_locality,
    destination_base_locality,
    COUNT(*) AS rides,
    ROUND(AVG(distance_km), 2) AS avg_dist_km
FROM staging.rides_cleaned
WHERE source_base_locality = 'Kothanur'
  AND destination_base_locality = 'Gottigere'
GROUP BY source_base_locality, destination_base_locality;

-- Q4: Completed payment channel breakdown (partial index target)
SELECT
    payment_method_clean,
    COUNT(*) AS completed_rides,
    SUM(total_fare_paise) / 100.0 AS gross_fare_inr
FROM staging.rides_cleaned
WHERE is_completed
  AND payment_method_clean = 'Paytm'
GROUP BY payment_method_clean;

-- Q5: Operational speed-anomaly monitoring (partial index target)
SELECT
    services,
    COUNT(*) AS anomalous_rides,
    ROUND(AVG(implied_speed_kmh), 2) AS avg_speed_kmh,
    MAX(implied_speed_kmh) AS max_speed_kmh
FROM staging.rides_cleaned
WHERE is_speed_implausible
  AND services = 'bike'
GROUP BY services;

-- Q6: Full-table monthly + service-line executive summary (intentionally full-scan baseline)
SELECT
    year_month,
    is_complete_calendar_month,
    service_line,
    COUNT(*) AS total_bookings,
    COUNT(*) FILTER (WHERE is_completed) AS completed_bookings,
    COALESCE(SUM(total_fare_paise) FILTER (WHERE is_completed), 0) / 100.0 AS gross_fare_inr
FROM staging.rides_cleaned
GROUP BY year_month, is_complete_calendar_month, service_line
ORDER BY year_month, service_line;
