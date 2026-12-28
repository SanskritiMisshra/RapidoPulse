-- RapidoPulse Phase 3: Idempotent SQL Loader for All 6 Dimensions (staging.rides_cleaned -> analytics.dim_*)

-- 1. Load analytics.dim_date (exact calendar span from staging)
INSERT INTO analytics.dim_date (
    date_key, actual_date, day_of_month, day_of_week_num, day_name,
    month_num, month_name, year_month, quarter_num, quarter_label,
    year_num, iso_week_num, is_weekend, is_complete_month, month_completeness_label
)
SELECT
    TO_CHAR(d::DATE, 'YYYYMMDD')::INTEGER AS date_key,
    d::DATE AS actual_date,
    EXTRACT(DAY FROM d)::SMALLINT AS day_of_month,
    (EXTRACT(ISODOW FROM d)::SMALLINT - 1)::SMALLINT AS day_of_week_num,
    TO_CHAR(d, 'FMDay') AS day_name,
    EXTRACT(MONTH FROM d)::SMALLINT AS month_num,
    TO_CHAR(d, 'FMMonth') AS month_name,
    TO_CHAR(d, 'YYYY-MM')::CHAR(7) AS year_month,
    EXTRACT(QUARTER FROM d)::SMALLINT AS quarter_num,
    (EXTRACT(YEAR FROM d)::TEXT || '-Q' || EXTRACT(QUARTER FROM d)::TEXT)::CHAR(7) AS quarter_label,
    EXTRACT(YEAR FROM d)::SMALLINT AS year_num,
    EXTRACT(WEEK FROM d)::SMALLINT AS iso_week_num,
    (EXTRACT(ISODOW FROM d) >= 6) AS is_weekend,
    (TO_CHAR(d, 'YYYY-MM') = '2024-07') AS is_complete_month,
    CASE WHEN TO_CHAR(d, 'YYYY-MM') = '2024-07' THEN 'Complete Month' ELSE 'Partial Month' END AS month_completeness_label
FROM generate_series(
    (SELECT MIN(ride_date) FROM staging.rides_cleaned),
    (SELECT MAX(ride_date) FROM staging.rides_cleaned),
    INTERVAL '1 day'
) AS d
ON CONFLICT (date_key) DO UPDATE SET
    is_complete_month = EXCLUDED.is_complete_month,
    month_completeness_label = EXCLUDED.month_completeness_label;

-- 2. Load analytics.dim_time (all 1,440 minute-of-day slots: 00:00..23:59)
INSERT INTO analytics.dim_time (
    time_key, hour_24, minute_of_hour, minute_of_day,
    time_label, hour_bucket, time_of_day_classification
)
SELECT
    ((m / 60) * 100 + (m % 60))::SMALLINT AS time_key,
    (m / 60)::SMALLINT AS hour_24,
    (m % 60)::SMALLINT AS minute_of_hour,
    m::SMALLINT AS minute_of_day,
    (LPAD((m / 60)::TEXT, 2, '0') || ':' || LPAD((m % 60)::TEXT, 2, '0'))::CHAR(5) AS time_label,
    (LPAD((m / 60)::TEXT, 2, '0') || ':00 - ' || LPAD((m / 60)::TEXT, 2, '0') || ':59') AS hour_bucket,
    CASE
        WHEN (m / 60) BETWEEN 0 AND 5 THEN 'Late Night (00-05)'
        WHEN (m / 60) BETWEEN 6 AND 11 THEN 'Morning (06-11)'
        WHEN (m / 60) BETWEEN 12 AND 17 THEN 'Afternoon (12-17)'
        ELSE 'Evening (18-23)'
    END AS time_of_day_classification
FROM generate_series(0, 1439) AS m
ON CONFLICT (time_key) DO NOTHING;

-- 3. Load analytics.dim_service (5 exact source categories, deterministic surrogate keys)
INSERT INTO analytics.dim_service (
    service_key, original_service_name, service_line, display_name, is_parcel_service
)
SELECT
    ROW_NUMBER() OVER (ORDER BY s.services)::SMALLINT AS service_key,
    s.services AS original_service_name,
    s.service_line,
    INITCAP(s.services) AS display_name,
    s.is_parcel_service
FROM (
    SELECT DISTINCT services, service_line, is_parcel_service
    FROM staging.rides_cleaned
) s
ON CONFLICT (original_service_name) DO UPDATE SET
    service_line = EXCLUDED.service_line,
    display_name = EXCLUDED.display_name,
    is_parcel_service = EXCLUDED.is_parcel_service;

-- 4. Load analytics.dim_ride_status (2 exact source statuses)
INSERT INTO analytics.dim_ride_status (
    status_key, original_status, display_status, is_completed, is_cancelled
)
SELECT
    CASE WHEN st.ride_status = 'completed' THEN 1 ELSE 2 END::SMALLINT AS status_key,
    st.ride_status AS original_status,
    INITCAP(st.ride_status) AS display_status,
    st.is_completed,
    st.is_cancelled
FROM (
    SELECT DISTINCT ride_status, is_completed, is_cancelled
    FROM staging.rides_cleaned
) st
ON CONFLICT (original_status) DO UPDATE SET
    display_status = EXCLUDED.display_status,
    is_completed = EXCLUDED.is_completed,
    is_cancelled = EXCLUDED.is_cancelled;

-- 5. Load analytics.dim_payment_method (4 observed digital rails + Not Applicable (Cancelled))
INSERT INTO analytics.dim_payment_method (
    payment_method_key, payment_method_clean, payment_channel_group, is_applicable_payment
)
SELECT
    ROW_NUMBER() OVER (
        ORDER BY
            CASE WHEN p.payment_method_clean = 'Not Applicable (Cancelled)' THEN 1 ELSE 0 END,
            p.payment_method_clean
    )::SMALLINT AS payment_method_key,
    p.payment_method_clean,
    CASE
        WHEN p.payment_method_clean = 'Not Applicable (Cancelled)' THEN 'Not Applicable'
        ELSE 'Digital / UPI-Wallet'
    END AS payment_channel_group,
    (p.payment_method_clean <> 'Not Applicable (Cancelled)') AS is_applicable_payment
FROM (
    SELECT DISTINCT payment_method_clean
    FROM staging.rides_cleaned
) p
ON CONFLICT (payment_method_clean) DO UPDATE SET
    payment_channel_group = EXCLUDED.payment_channel_group,
    is_applicable_payment = EXCLUDED.is_applicable_payment;

-- 6. Load analytics.dim_location (union of pickup & drop localities; documents 7 duplicate-generator base areas)
WITH all_locs AS (
    SELECT
        source_raw AS original_locality_name,
        source_base_locality AS derived_base_locality,
        source_suffix AS extracted_suffix,
        is_synthetic_suffix_source AS is_synthetic_non_bangalore_suffix
    FROM staging.rides_cleaned
    UNION
    SELECT
        destination_raw AS original_locality_name,
        destination_base_locality AS derived_base_locality,
        destination_suffix AS extracted_suffix,
        is_synthetic_suffix_destination AS is_synthetic_non_bangalore_suffix
    FROM staging.rides_cleaned
)
INSERT INTO analytics.dim_location (
    location_key,
    original_locality_name,
    derived_base_locality,
    extracted_suffix,
    is_locality_normalized,
    is_synthetic_non_bangalore_suffix,
    is_duplicate_generator_base_locality
)
SELECT
    ROW_NUMBER() OVER (ORDER BY l.original_locality_name)::INTEGER AS location_key,
    l.original_locality_name,
    l.derived_base_locality,
    l.extracted_suffix,
    (l.original_locality_name <> l.derived_base_locality) AS is_locality_normalized,
    l.is_synthetic_non_bangalore_suffix,
    (l.derived_base_locality IN (
        'Kothanur', 'Ramamurthy Nagar', 'Banaswadi', 'Kalyan Nagar',
        'HRBR Layout', 'Hulimavu', 'Gottigere'
    )) AS is_duplicate_generator_base_locality
FROM all_locs l
ON CONFLICT (original_locality_name) DO UPDATE SET
    derived_base_locality = EXCLUDED.derived_base_locality,
    extracted_suffix = EXCLUDED.extracted_suffix,
    is_locality_normalized = EXCLUDED.is_locality_normalized,
    is_synthetic_non_bangalore_suffix = EXCLUDED.is_synthetic_non_bangalore_suffix,
    is_duplicate_generator_base_locality = EXCLUDED.is_duplicate_generator_base_locality;
