-- RapidoPulse Phase 3: Dimensional Star Schema Integrity & Mapping Validation Checks
-- Verifies dimension cardinality, PK uniqueness, FK integrity, exact 50,000 fact grain,
-- all 12 quality flags, partial-month classification, role-playing locality mapping, and no fabricated records.

WITH checks AS (
    SELECT
        'STAR-001' AS check_code,
        'Fact table exact row count matches staging (50,000)' AS check_name,
        'CRITICAL' AS severity,
        '50000' AS expected_value,
        (SELECT COUNT(*)::TEXT FROM analytics.fact_rides) AS actual_value,
        CASE WHEN (SELECT COUNT(*) FROM analytics.fact_rides) = 50000
              AND (SELECT COUNT(*) FROM analytics.fact_rides) = (SELECT COUNT(*) FROM staging.rides_cleaned)
             THEN 'PASS' ELSE 'FAIL' END AS status,
        'Verifies zero rows dropped or duplicated between staging.rides_cleaned and analytics.fact_rides.' AS details
    UNION ALL
    SELECT
        'STAR-002',
        'One fact row per ride_id and zero missing staging rides',
        'CRITICAL',
        'uniq=50000, missing=0',
        FORMAT(
            'uniq=%s, missing=%s',
            (SELECT COUNT(DISTINCT ride_id) FROM analytics.fact_rides),
            (SELECT COUNT(*) FROM staging.rides_cleaned s LEFT JOIN analytics.fact_rides f ON f.ride_id = s.ride_id WHERE f.ride_id IS NULL)
        ),
        CASE WHEN (SELECT COUNT(DISTINCT ride_id) FROM analytics.fact_rides) = 50000
              AND (SELECT COUNT(*) FROM staging.rides_cleaned s LEFT JOIN analytics.fact_rides f ON f.ride_id = s.ride_id WHERE f.ride_id IS NULL) = 0
             THEN 'PASS' ELSE 'FAIL' END,
        'Confirms strict 1:1 ride_id grain and complete anti-join coverage.'
    UNION ALL
    SELECT
        'STAR-003',
        'Dimension key cardinalities match exact source domains (zero fabricated records)',
        'CRITICAL',
        'date=61, time=1440, svc=5, status=2, pay=5, loc=13364',
        FORMAT(
            'date=%s, time=%s, svc=%s, status=%s, pay=%s, loc=%s',
            (SELECT COUNT(*) FROM analytics.dim_date),
            (SELECT COUNT(*) FROM analytics.dim_time),
            (SELECT COUNT(*) FROM analytics.dim_service),
            (SELECT COUNT(*) FROM analytics.dim_ride_status),
            (SELECT COUNT(*) FROM analytics.dim_payment_method),
            (SELECT COUNT(*) FROM analytics.dim_location)
        ),
        CASE WHEN (SELECT COUNT(*) FROM analytics.dim_date) = 61
              AND (SELECT COUNT(*) FROM analytics.dim_time) = 1440
              AND (SELECT COUNT(*) FROM analytics.dim_service) = 5
              AND (SELECT COUNT(*) FROM analytics.dim_ride_status) = 2
              AND (SELECT COUNT(*) FROM analytics.dim_payment_method) = 5
              AND (SELECT COUNT(*) FROM analytics.dim_location) = 13364
             THEN 'PASS' ELSE 'FAIL' END,
        'Verifies exact source cardinality; confirms no Cash/Card or extra service categories were fabricated.'
    UNION ALL
    SELECT
        'STAR-004',
        'Zero orphan foreign keys across all 7 fact_rides FK columns',
        'CRITICAL',
        '0 orphans',
        (
            SELECT (
                (SELECT COUNT(*) FROM analytics.fact_rides f LEFT JOIN analytics.dim_date d ON d.date_key = f.date_key WHERE d.date_key IS NULL) +
                (SELECT COUNT(*) FROM analytics.fact_rides f LEFT JOIN analytics.dim_time t ON t.time_key = f.time_key WHERE t.time_key IS NULL) +
                (SELECT COUNT(*) FROM analytics.fact_rides f LEFT JOIN analytics.dim_service s ON s.service_key = f.service_key WHERE s.service_key IS NULL) +
                (SELECT COUNT(*) FROM analytics.fact_rides f LEFT JOIN analytics.dim_ride_status st ON st.status_key = f.status_key WHERE st.status_key IS NULL) +
                (SELECT COUNT(*) FROM analytics.fact_rides f LEFT JOIN analytics.dim_payment_method p ON p.payment_method_key = f.payment_method_key WHERE p.payment_method_key IS NULL) +
                (SELECT COUNT(*) FROM analytics.fact_rides f LEFT JOIN analytics.dim_location lp ON lp.location_key = f.pickup_location_key WHERE lp.location_key IS NULL) +
                (SELECT COUNT(*) FROM analytics.fact_rides f LEFT JOIN analytics.dim_location ld ON ld.location_key = f.drop_location_key WHERE ld.location_key IS NULL)
            )::TEXT || ' orphans'
        ),
        CASE WHEN (
            (SELECT COUNT(*) FROM analytics.fact_rides f LEFT JOIN analytics.dim_date d ON d.date_key = f.date_key WHERE d.date_key IS NULL) +
            (SELECT COUNT(*) FROM analytics.fact_rides f LEFT JOIN analytics.dim_time t ON t.time_key = f.time_key WHERE t.time_key IS NULL) +
            (SELECT COUNT(*) FROM analytics.fact_rides f LEFT JOIN analytics.dim_service s ON s.service_key = f.service_key WHERE s.service_key IS NULL) +
            (SELECT COUNT(*) FROM analytics.fact_rides f LEFT JOIN analytics.dim_ride_status st ON st.status_key = f.status_key WHERE st.status_key IS NULL) +
            (SELECT COUNT(*) FROM analytics.fact_rides f LEFT JOIN analytics.dim_payment_method p ON p.payment_method_key = f.payment_method_key WHERE p.payment_method_key IS NULL) +
            (SELECT COUNT(*) FROM analytics.fact_rides f LEFT JOIN analytics.dim_location lp ON lp.location_key = f.pickup_location_key WHERE lp.location_key IS NULL) +
            (SELECT COUNT(*) FROM analytics.fact_rides f LEFT JOIN analytics.dim_location ld ON ld.location_key = f.drop_location_key WHERE ld.location_key IS NULL)
        ) = 0 THEN 'PASS' ELSE 'FAIL' END,
        'Checks all 7 star-schema foreign key joins.'
    UNION ALL
    SELECT
        'STAR-005',
        'No FLOAT or DOUBLE PRECISION columns in analytics schema',
        'CRITICAL',
        '0',
        (SELECT COUNT(*)::TEXT FROM information_schema.columns WHERE table_schema = 'analytics' AND data_type IN ('real', 'double precision')),
        CASE WHEN (SELECT COUNT(*) FROM information_schema.columns WHERE table_schema = 'analytics' AND data_type IN ('real', 'double precision')) = 0
             THEN 'PASS' ELSE 'FAIL' END,
        'Enforces exact NUMERIC and BIGINT paise types across all analytics tables and views.'
    UNION ALL
    SELECT
        'STAR-006',
        'All 12 quality flags match staging.rides_cleaned row-for-row',
        'CRITICAL',
        '0 mismatches',
        (
            SELECT COUNT(*)::TEXT || ' mismatches'
            FROM analytics.fact_rides f
            INNER JOIN staging.rides_cleaned s ON s.ride_id = f.ride_id
            WHERE f.is_speed_implausible <> s.is_speed_implausible
               OR f.is_speed_gt_60_kmh <> s.is_speed_gt_60_kmh
               OR f.is_speed_extreme_gt_100_kmh <> s.is_speed_extreme_gt_100_kmh
               OR f.is_speed_low_lt_3_kmh <> s.is_speed_low_lt_3_kmh
               OR f.is_self_loop_raw <> s.is_self_loop_raw
               OR f.is_self_loop_base_locality <> s.is_self_loop_base_locality
               OR f.is_cancelled_with_telemetry <> s.is_cancelled_with_telemetry
               OR f.is_payment_literal_nan <> s.is_payment_literal_nan
               OR f.has_total_fare_float_drift <> s.has_total_fare_float_drift
               OR f.is_synthetic_suffix_source <> s.is_synthetic_suffix_source
               OR f.is_synthetic_suffix_destination <> s.is_synthetic_suffix_destination
               OR f.is_fare_per_km_extreme <> s.is_fare_per_km_extreme
        ),
        CASE WHEN (
            SELECT COUNT(*)
            FROM analytics.fact_rides f
            INNER JOIN staging.rides_cleaned s ON s.ride_id = f.ride_id
            WHERE f.is_speed_implausible <> s.is_speed_implausible
               OR f.is_speed_gt_60_kmh <> s.is_speed_gt_60_kmh
               OR f.is_speed_extreme_gt_100_kmh <> s.is_speed_extreme_gt_100_kmh
               OR f.is_speed_low_lt_3_kmh <> s.is_speed_low_lt_3_kmh
               OR f.is_self_loop_raw <> s.is_self_loop_raw
               OR f.is_self_loop_base_locality <> s.is_self_loop_base_locality
               OR f.is_cancelled_with_telemetry <> s.is_cancelled_with_telemetry
               OR f.is_payment_literal_nan <> s.is_payment_literal_nan
               OR f.has_total_fare_float_drift <> s.has_total_fare_float_drift
               OR f.is_synthetic_suffix_source <> s.is_synthetic_suffix_source
               OR f.is_synthetic_suffix_destination <> s.is_synthetic_suffix_destination
               OR f.is_fare_per_km_extreme <> s.is_fare_per_km_extreme
        ) = 0 THEN 'PASS' ELSE 'FAIL' END,
        'Exact row-by-row parity of all 12 quality flags between staging and fact_rides.'
    UNION ALL
    SELECT
        'STAR-007',
        'Role-playing pickup and drop locality mapping matches staging row-for-row',
        'CRITICAL',
        '0 mismatches',
        (
            SELECT COUNT(*)::TEXT || ' mismatches'
            FROM analytics.fact_rides f
            INNER JOIN staging.rides_cleaned s ON s.ride_id = f.ride_id
            INNER JOIN analytics.dim_location lp ON lp.location_key = f.pickup_location_key
            INNER JOIN analytics.dim_location ld ON ld.location_key = f.drop_location_key
            WHERE lp.original_locality_name <> s.source_raw
               OR ld.original_locality_name <> s.destination_raw
               OR lp.derived_base_locality <> s.source_base_locality
               OR ld.derived_base_locality <> s.destination_base_locality
        ),
        CASE WHEN (
            SELECT COUNT(*)
            FROM analytics.fact_rides f
            INNER JOIN staging.rides_cleaned s ON s.ride_id = f.ride_id
            INNER JOIN analytics.dim_location lp ON lp.location_key = f.pickup_location_key
            INNER JOIN analytics.dim_location ld ON ld.location_key = f.drop_location_key
            WHERE lp.original_locality_name <> s.source_raw
               OR ld.original_locality_name <> s.destination_raw
               OR lp.derived_base_locality <> s.source_base_locality
               OR ld.derived_base_locality <> s.destination_base_locality
        ) = 0 THEN 'PASS' ELSE 'FAIL' END,
        'Verifies role-playing dim_location resolves pickup and drop independently with zero corruption.'
    UNION ALL
    SELECT
        'STAR-008',
        'Partial-month handling in dim_date distinguishes July (31d) vs June (14d) & August (16d)',
        'HIGH',
        'complete=31, partial=30',
        FORMAT(
            'complete=%s, partial=%s',
            (SELECT COUNT(*) FROM analytics.dim_date WHERE is_complete_month),
            (SELECT COUNT(*) FROM analytics.dim_date WHERE NOT is_complete_month)
        ),
        CASE WHEN (SELECT COUNT(*) FROM analytics.dim_date WHERE is_complete_month AND year_month = '2024-07') = 31
              AND (SELECT COUNT(*) FROM analytics.dim_date WHERE NOT is_complete_month AND year_month IN ('2024-06', '2024-08')) = 30
             THEN 'PASS' ELSE 'FAIL' END,
        'Verifies complete vs partial calendar month flags in dim_date.'
    UNION ALL
    SELECT
        'STAR-009',
        'Seven duplicate-generator base localities preserved and flagged in dim_location',
        'HIGH',
        '7 flagged base localities',
        (SELECT COUNT(DISTINCT derived_base_locality)::TEXT || ' flagged base localities' FROM analytics.dim_location WHERE is_duplicate_generator_base_locality),
        CASE WHEN (SELECT COUNT(DISTINCT derived_base_locality) FROM analytics.dim_location WHERE is_duplicate_generator_base_locality) = 7
             THEN 'PASS' ELSE 'FAIL' END,
        'Flags Kothanur, Ramamurthy Nagar, Banaswadi, Kalyan Nagar, HRBR Layout, Hulimavu, Gottigere.'
    UNION ALL
    SELECT
        'STAR-010',
        'Completed + Cancelled = 50,000 and Passenger + Parcel = 50,000 via views (zero fan-out)',
        'CRITICAL',
        'status_sum=50000, line_sum=50000, daily_sum=50000, hourly_sum=50000, pickup_sum=50000, drop_sum=50000',
        FORMAT(
            'status_sum=%s, line_sum=%s, daily_sum=%s, hourly_sum=%s, pickup_sum=%s, drop_sum=%s',
            (SELECT SUM(booking_count) FROM analytics.vw_completed_vs_cancelled_metrics),
            (SELECT SUM(total_bookings) FROM analytics.vw_service_line_performance),
            (SELECT SUM(total_bookings) FROM analytics.vw_daily_ride_distribution),
            (SELECT SUM(total_bookings) FROM analytics.vw_hourly_ride_distribution),
            (SELECT SUM(pickup_bookings) FROM analytics.vw_pickup_drop_locality_analysis),
            (SELECT SUM(drop_bookings) FROM analytics.vw_pickup_drop_locality_analysis)
        ),
        CASE WHEN (SELECT SUM(booking_count) FROM analytics.vw_completed_vs_cancelled_metrics) = 50000
              AND (SELECT SUM(total_bookings) FROM analytics.vw_service_line_performance) = 50000
              AND (SELECT SUM(total_bookings) FROM analytics.vw_daily_ride_distribution) = 50000
              AND (SELECT SUM(total_bookings) FROM analytics.vw_hourly_ride_distribution) = 50000
              AND (SELECT SUM(pickup_bookings) FROM analytics.vw_pickup_drop_locality_analysis) = 50000
              AND (SELECT SUM(drop_bookings) FROM analytics.vw_pickup_drop_locality_analysis) = 50000
             THEN 'PASS' ELSE 'FAIL' END,
        'Proves zero join fan-out or double counting across every analytical view.'
)
SELECT * FROM checks ORDER BY check_code;
