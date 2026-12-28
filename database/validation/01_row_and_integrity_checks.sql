-- RapidoPulse Phase 2: Independent PostgreSQL Row, Integrity, Normalization & Quality-Flag Checks
-- Returns one deterministic row per validation check for audit logging and reporting.

WITH checks AS (
    -- 1. Row counts in raw and staging
    SELECT
        'VAL-001' AS check_code,
        'Raw table exact row count' AS check_name,
        'CRITICAL' AS severity,
        '50000' AS expected_value,
        (SELECT COUNT(*)::TEXT FROM raw.rides_source) AS actual_value,
        CASE WHEN (SELECT COUNT(*) FROM raw.rides_source) = 50000 THEN 'PASS' ELSE 'FAIL' END AS status,
        'Verifies all 50,000 source CSV records landed in raw.rides_source.' AS details
    UNION ALL
    SELECT
        'VAL-002',
        'Staging table exact row count',
        'CRITICAL',
        '50000',
        (SELECT COUNT(*)::TEXT FROM staging.rides_cleaned),
        CASE WHEN (SELECT COUNT(*) FROM staging.rides_cleaned) = 50000 THEN 'PASS' ELSE 'FAIL' END,
        'Verifies zero records dropped during staging transformation.'
    UNION ALL
    -- 2. Missing source records (anti-join raw -> staging)
    SELECT
        'VAL-003',
        'Zero missing raw records in staging',
        'CRITICAL',
        '0',
        (SELECT COUNT(*)::TEXT FROM raw.rides_source r LEFT JOIN staging.rides_cleaned s ON s.ride_id = r.ride_id WHERE s.ride_id IS NULL),
        CASE WHEN (SELECT COUNT(*) FROM raw.rides_source r LEFT JOIN staging.rides_cleaned s ON s.ride_id = r.ride_id WHERE s.ride_id IS NULL) = 0 THEN 'PASS' ELSE 'FAIL' END,
        'Every ride_id in raw.rides_source exists in staging.rides_cleaned.'
    UNION ALL
    -- 3. Unique ride_id values in raw and staging
    SELECT
        'VAL-004',
        'Unique ride_id count matches row count',
        'CRITICAL',
        '50000',
        (SELECT COUNT(DISTINCT ride_id)::TEXT FROM staging.rides_cleaned),
        CASE WHEN (SELECT COUNT(DISTINCT ride_id) FROM staging.rides_cleaned) = (SELECT COUNT(*) FROM staging.rides_cleaned) THEN 'PASS' ELSE 'FAIL' END,
        'Confirms 1:1 grain per ride_id with zero duplicate keys.'
    UNION ALL
    -- 4. Valid service categories and ride statuses
    SELECT
        'VAL-005',
        'Zero invalid service or status categories',
        'CRITICAL',
        '0',
        (SELECT COUNT(*)::TEXT FROM staging.rides_cleaned WHERE services NOT IN ('bike','bike lite','cab economy','auto','parcel') OR ride_status NOT IN ('completed','cancelled')),
        CASE WHEN (SELECT COUNT(*) FROM staging.rides_cleaned WHERE services NOT IN ('bike','bike lite','cab economy','auto','parcel') OR ride_status NOT IN ('completed','cancelled')) = 0 THEN 'PASS' ELSE 'FAIL' END,
        'Validates allowed domain values for services and ride_status.'
    UNION ALL
    -- 5. Cancellation & payment normalization (raw untouched, staging normalized)
    SELECT
        'VAL-006',
        'Cancelled payment normalization preserves raw literal nan',
        'HIGH',
        'raw_nan=5036, staging_na=5036, staging_nan=0',
        (
            SELECT FORMAT(
                'raw_nan=%s, staging_na=%s, staging_nan=%s',
                (SELECT COUNT(*) FROM raw.rides_source WHERE LOWER(TRIM(payment_method)) = 'nan'),
                (SELECT COUNT(*) FROM staging.rides_cleaned WHERE is_cancelled AND payment_method_clean = 'Not Applicable (Cancelled)'),
                (SELECT COUNT(*) FROM staging.rides_cleaned WHERE LOWER(payment_method_clean) = 'nan')
            )
        ),
        CASE WHEN
            (SELECT COUNT(*) FROM raw.rides_source WHERE LOWER(TRIM(payment_method)) = 'nan') = 5036
            AND (SELECT COUNT(*) FROM staging.rides_cleaned WHERE is_cancelled AND payment_method_clean = 'Not Applicable (Cancelled)') = 5036
            AND (SELECT COUNT(*) FROM staging.rides_cleaned WHERE LOWER(payment_method_clean) = 'nan') = 0
            AND (SELECT COUNT(*) FROM staging.rides_cleaned WHERE is_completed AND payment_method_clean = 'Not Applicable (Cancelled)') = 0
        THEN 'PASS' ELSE 'FAIL' END,
        'Raw layer preserves literal nan; staging maps cancelled payments cleanly without touching raw.'
    UNION ALL
    -- 6. Financial column types strictly NUMERIC / BIGINT (zero FLOAT/DOUBLE PRECISION)
    SELECT
        'VAL-007',
        'No FLOAT or DOUBLE PRECISION columns in staging',
        'CRITICAL',
        '0',
        (SELECT COUNT(*)::TEXT FROM information_schema.columns WHERE table_schema = 'staging' AND table_name = 'rides_cleaned' AND data_type IN ('real', 'double precision')),
        CASE WHEN (SELECT COUNT(*) FROM information_schema.columns WHERE table_schema = 'staging' AND table_name = 'rides_cleaned' AND data_type IN ('real', 'double precision')) = 0 THEN 'PASS' ELSE 'FAIL' END,
        'Enforces exact NUMERIC and BIGINT paise types for financial and distance precision.'
    UNION ALL
    -- 7. Quality flag rule consistency verification
    SELECT
        'VAL-008',
        'Speed anomaly flags match exact mathematical rules',
        'HIGH',
        '0 mismatches',
        (
            SELECT COUNT(*)::TEXT FROM staging.rides_cleaned
            WHERE is_speed_gt_60_kmh <> (distance_km * 60.0 > duration_min::NUMERIC * 60.0)
               OR is_speed_extreme_gt_100_kmh <> (distance_km * 60.0 > duration_min::NUMERIC * 100.0)
               OR is_speed_low_lt_3_kmh <> (distance_km * 60.0 < duration_min::NUMERIC * 3.0)
               OR is_speed_implausible <> (is_speed_gt_60_kmh OR is_speed_low_lt_3_kmh)
        ) || ' mismatches',
        CASE WHEN (
            SELECT COUNT(*) FROM staging.rides_cleaned
            WHERE is_speed_gt_60_kmh <> (distance_km * 60.0 > duration_min::NUMERIC * 60.0)
               OR is_speed_extreme_gt_100_kmh <> (distance_km * 60.0 > duration_min::NUMERIC * 100.0)
               OR is_speed_low_lt_3_kmh <> (distance_km * 60.0 < duration_min::NUMERIC * 3.0)
               OR is_speed_implausible <> (is_speed_gt_60_kmh OR is_speed_low_lt_3_kmh)
        ) = 0 THEN 'PASS' ELSE 'FAIL' END,
        'Verifies is_speed_gt_60_kmh, is_speed_extreme_gt_100_kmh, is_speed_low_lt_3_kmh, and is_speed_implausible.'
    UNION ALL
    SELECT
        'VAL-009',
        'Self-loop and cancelled-telemetry flags match rules',
        'HIGH',
        '0 mismatches',
        (
            SELECT COUNT(*)::TEXT FROM staging.rides_cleaned
            WHERE is_self_loop_raw <> (source_raw = destination_raw)
               OR is_self_loop_base_locality <> (source_base_locality = destination_base_locality)
               OR is_cancelled_with_telemetry <> (is_cancelled AND distance_km IS NOT NULL AND duration_min IS NOT NULL)
        ) || ' mismatches',
        CASE WHEN (
            SELECT COUNT(*) FROM staging.rides_cleaned
            WHERE is_self_loop_raw <> (source_raw = destination_raw)
               OR is_self_loop_base_locality <> (source_base_locality = destination_base_locality)
               OR is_cancelled_with_telemetry <> (is_cancelled AND distance_km IS NOT NULL AND duration_min IS NOT NULL)
        ) = 0 THEN 'PASS' ELSE 'FAIL' END,
        'Verifies exact self-loop, base-locality intra-area, and cancelled-telemetry flags.'
    UNION ALL
    -- 8. Derived base locality completeness (152 Bangalore localities, 0 empty)
    SELECT
        'VAL-010',
        'Derived base localities non-empty and exact cardinality',
        'MEDIUM',
        'src=152, dst=152, blanks=0',
        (
            SELECT FORMAT(
                'src=%s, dst=%s, blanks=%s',
                COUNT(DISTINCT source_base_locality),
                COUNT(DISTINCT destination_base_locality),
                COUNT(*) FILTER (WHERE source_base_locality = '' OR destination_base_locality = '')
            )
            FROM staging.rides_cleaned
        ),
        CASE WHEN (
            SELECT COUNT(DISTINCT source_base_locality) = 152
               AND COUNT(DISTINCT destination_base_locality) = 152
               AND COUNT(*) FILTER (WHERE source_base_locality = '' OR destination_base_locality = '') = 0
            FROM staging.rides_cleaned
        ) THEN 'PASS' ELSE 'FAIL' END,
        'Confirms deterministic SQL locality parsing matches 152 base localities with zero blanks.'
    UNION ALL
    -- 9. Analytics schema exists (empty in Phase 2; populated with star schema in Phase 3+)
    SELECT
        'VAL-011',
        'Analytics schema provisioned and governed',
        'INFO',
        'schema exists (>= 0 tables)',
        (SELECT COUNT(*)::TEXT || ' tables' FROM information_schema.tables WHERE table_schema = 'analytics'),
        CASE WHEN EXISTS (SELECT 1 FROM information_schema.schemata WHERE schema_name = 'analytics') THEN 'PASS' ELSE 'FAIL' END,
        'Verifies analytics schema exists (empty during Phase 2; dimensional star schema in Phase 3+).'
    UNION ALL
    -- 10. Non-destructive synthetic anomaly warning summary (expected WARNING for governance visibility)
    SELECT
        'VAL-012',
        'Synthetic data quality flags retained (non-destructive)',
        'INFO',
        'All 50,000 rows retained with flags',
        (
            SELECT FORMAT(
                'speed_gt60=%s, speed_gt100=%s, speed_lt3=%s, self_loop=%s, base_intra=%s, canc_telem=%s',
                COUNT(*) FILTER (WHERE is_speed_gt_60_kmh),
                COUNT(*) FILTER (WHERE is_speed_extreme_gt_100_kmh),
                COUNT(*) FILTER (WHERE is_speed_low_lt_3_kmh),
                COUNT(*) FILTER (WHERE is_self_loop_raw),
                COUNT(*) FILTER (WHERE is_self_loop_base_locality),
                COUNT(*) FILTER (WHERE is_cancelled_with_telemetry)
            )
            FROM staging.rides_cleaned
        ),
        'WARNING',
        'Dataset contains verified synthetic anomalies retained via flags; must not be represented as real Rapido telemetry.'
)
SELECT * FROM checks ORDER BY check_code;
