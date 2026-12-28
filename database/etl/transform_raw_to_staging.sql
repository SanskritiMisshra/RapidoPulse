-- RapidoPulse Phase 2: Idempotent Set-Based SQL Transformation (raw.rides_source -> staging.rides_cleaned)
-- Preserves all 50,000 records; uses exact PostgreSQL NUMERIC and BIGINT paise (zero FLOAT/DOUBLE).
-- Expects parameter %(etl_run_id)s passed by rapidopulse.db.etl (or psql variable).

WITH parsed AS (
    SELECT
        r.ride_id::CHAR(18) AS ride_id,
        TRIM(r.services) AS services,
        CASE
            WHEN TRIM(r.services) = 'parcel' THEN 'Parcel Logistics'
            ELSE 'Passenger Mobility'
        END AS service_line,
        (TRIM(r.services) = 'parcel') AS is_parcel_service,
        r.date::DATE AS ride_date,
        DATE_TRUNC('second', r.time::TIME)::TIME(0) AS ride_time,
        r.time AS ride_time_raw,
        (r.date::DATE + DATE_TRUNC('second', r.time::TIME))::TIMESTAMP(0) AS ride_timestamp,
        TO_CHAR(r.date::DATE, 'YYYY-MM')::CHAR(7) AS year_month,
        (TO_CHAR(r.date::DATE, 'YYYY-MM') = '2024-07') AS is_complete_calendar_month,
        TO_CHAR(r.date::DATE, 'FMDay') AS day_of_week,
        (EXTRACT(ISODOW FROM r.date::DATE)::SMALLINT - 1)::SMALLINT AS day_of_week_num,
        (EXTRACT(ISODOW FROM r.date::DATE) >= 6) AS is_weekend,
        EXTRACT(HOUR FROM r.time::TIME)::SMALLINT AS hour_24,
        CASE
            WHEN EXTRACT(HOUR FROM r.time::TIME) BETWEEN 0 AND 5 THEN 'Late Night (00-05)'
            WHEN EXTRACT(HOUR FROM r.time::TIME) BETWEEN 6 AND 11 THEN 'Morning (06-11)'
            WHEN EXTRACT(HOUR FROM r.time::TIME) BETWEEN 12 AND 17 THEN 'Afternoon (12-17)'
            ELSE 'Evening (18-23)'
        END AS day_part,
        TRIM(r.ride_status) AS ride_status,
        (TRIM(r.ride_status) = 'completed') AS is_completed,
        (TRIM(r.ride_status) = 'cancelled') AS is_cancelled,
        TRIM(r.source) AS source_raw,
        TRIM(r.destination) AS destination_raw,
        CASE
            WHEN TRIM(r.source) ~ '\s+[0-9]+(st|nd|rd|th)\s+(Stage|Block)$'
                THEN regexp_replace(TRIM(r.source), '\s+[0-9]+(st|nd|rd|th)\s+(Stage|Block)$', '')
            ELSE regexp_replace(TRIM(r.source), '\s+[^ ]+$', '')
        END AS source_base_locality,
        CASE
            WHEN TRIM(r.source) ~ '\s+[0-9]+(st|nd|rd|th)\s+(Stage|Block)$'
                THEN substring(TRIM(r.source) FROM '[0-9]+(st|nd|rd|th)\s+(Stage|Block)$')
            ELSE substring(TRIM(r.source) FROM '[^ ]+$')
        END AS source_suffix,
        CASE
            WHEN TRIM(r.destination) ~ '\s+[0-9]+(st|nd|rd|th)\s+(Stage|Block)$'
                THEN regexp_replace(TRIM(r.destination), '\s+[0-9]+(st|nd|rd|th)\s+(Stage|Block)$', '')
            ELSE regexp_replace(TRIM(r.destination), '\s+[^ ]+$', '')
        END AS destination_base_locality,
        CASE
            WHEN TRIM(r.destination) ~ '\s+[0-9]+(st|nd|rd|th)\s+(Stage|Block)$'
                THEN substring(TRIM(r.destination) FROM '[0-9]+(st|nd|rd|th)\s+(Stage|Block)$')
            ELSE substring(TRIM(r.destination) FROM '[^ ]+$')
        END AS destination_suffix,
        TRIM(r.duration)::SMALLINT AS duration_min,
        ROUND(TRIM(r.distance)::NUMERIC, 2)::NUMERIC(6,2) AS distance_km,
        CASE
            WHEN NULLIF(TRIM(r.ride_charge), '') IS NULL THEN NULL
            ELSE ROUND(TRIM(r.ride_charge)::NUMERIC * 100)::BIGINT
        END AS ride_charge_paise,
        CASE
            WHEN NULLIF(TRIM(r.misc_charge), '') IS NULL THEN NULL
            ELSE ROUND(TRIM(r.misc_charge)::NUMERIC * 100)::BIGINT
        END AS misc_charge_paise,
        CASE
            WHEN NULLIF(TRIM(r.total_fare), '') IS NULL THEN NULL
            ELSE ROUND(TRIM(r.total_fare)::NUMERIC * 100)::BIGINT
        END AS total_fare_paise,
        r.payment_method AS payment_method_raw,
        (LOWER(TRIM(r.payment_method)) = 'nan') AS is_payment_literal_nan,
        CASE
            WHEN LOWER(TRIM(r.payment_method)) IN ('nan', 'null', 'na', '') THEN 'Not Applicable (Cancelled)'
            ELSE TRIM(r.payment_method)
        END AS payment_method_clean,
        (TRIM(r.total_fare) ~ '^-?[0-9]+\.[0-9]{3,}$') AS has_total_fare_float_drift,
        r.source_file_sha256
    FROM raw.rides_source r
),
enriched AS (
    SELECT
        p.*,
        (p.source_base_locality || ' -> ' || p.destination_base_locality) AS base_od_corridor,
        (p.ride_charge_paise / 100.0)::NUMERIC(10,2) AS ride_charge_inr,
        (p.misc_charge_paise / 100.0)::NUMERIC(10,2) AS misc_charge_inr,
        (p.total_fare_paise / 100.0)::NUMERIC(10,2) AS total_fare_inr,
        ROUND((p.distance_km * 60.0) / p.duration_min::NUMERIC, 2)::NUMERIC(8,2) AS implied_speed_kmh,
        CASE
            WHEN p.is_completed AND p.distance_km > 0
                THEN ROUND((p.total_fare_paise / 100.0) / p.distance_km, 2)::NUMERIC(10,2)
            ELSE NULL
        END AS fare_per_km_inr,
        (p.distance_km * 60.0 > p.duration_min::NUMERIC * 60.0) AS is_speed_gt_60_kmh,
        (p.distance_km * 60.0 > p.duration_min::NUMERIC * 100.0) AS is_speed_extreme_gt_100_kmh,
        (p.distance_km * 60.0 < p.duration_min::NUMERIC * 3.0) AS is_speed_low_lt_3_kmh,
        (p.source_raw = p.destination_raw) AS is_self_loop_raw,
        (p.source_base_locality = p.destination_base_locality) AS is_self_loop_base_locality,
        (p.is_cancelled AND p.distance_km IS NOT NULL AND p.duration_min IS NOT NULL) AS is_cancelled_with_telemetry,
        (p.source_suffix IN (
            'Harbor', 'Pier', 'Quay', 'Bay', 'Cove', 'Dam', 'Mews', 'Cutting', 'Cut',
            'Works', 'Arc', 'Pointe', 'Ridge', 'Pass', 'Valley', 'Quarry', 'Esplanade',
            'Promenade', 'Alcove', 'Depot', 'Landing'
        )) AS is_synthetic_suffix_source,
        (p.destination_suffix IN (
            'Harbor', 'Pier', 'Quay', 'Bay', 'Cove', 'Dam', 'Mews', 'Cutting', 'Cut',
            'Works', 'Arc', 'Pointe', 'Ridge', 'Pass', 'Valley', 'Quarry', 'Esplanade',
            'Promenade', 'Alcove', 'Depot', 'Landing'
        )) AS is_synthetic_suffix_destination,
        CASE
            WHEN p.is_completed AND p.distance_km > 0 THEN
                ((p.total_fare_paise / 100.0) > (p.distance_km * 100.0))
                OR ((p.total_fare_paise / 100.0) < (p.distance_km * 5.0))
            ELSE FALSE
        END AS is_fare_per_km_extreme
    FROM parsed p
),
upserted AS (
    INSERT INTO staging.rides_cleaned (
        ride_id, services, service_line, is_parcel_service,
        ride_date, ride_time, ride_time_raw, ride_timestamp,
        year_month, is_complete_calendar_month, day_of_week, day_of_week_num, is_weekend,
        hour_24, day_part, ride_status, is_completed, is_cancelled,
        source_raw, destination_raw, source_base_locality, source_suffix,
        destination_base_locality, destination_suffix, base_od_corridor,
        duration_min, distance_km,
        ride_charge_paise, misc_charge_paise, total_fare_paise,
        ride_charge_inr, misc_charge_inr, total_fare_inr,
        payment_method_raw, payment_method_clean,
        implied_speed_kmh, fare_per_km_inr,
        is_speed_implausible, is_speed_gt_60_kmh, is_speed_extreme_gt_100_kmh, is_speed_low_lt_3_kmh,
        is_self_loop_raw, is_self_loop_base_locality, is_cancelled_with_telemetry,
        is_payment_literal_nan, has_total_fare_float_drift,
        is_synthetic_suffix_source, is_synthetic_suffix_destination, is_fare_per_km_extreme,
        source_file_sha256, etl_run_id, transformed_at
    )
    SELECT
        e.ride_id, e.services, e.service_line, e.is_parcel_service,
        e.ride_date, e.ride_time, e.ride_time_raw, e.ride_timestamp,
        e.year_month, e.is_complete_calendar_month, e.day_of_week, e.day_of_week_num, e.is_weekend,
        e.hour_24, e.day_part, e.ride_status, e.is_completed, e.is_cancelled,
        e.source_raw, e.destination_raw, e.source_base_locality, e.source_suffix,
        e.destination_base_locality, e.destination_suffix, e.base_od_corridor,
        e.duration_min, e.distance_km,
        e.ride_charge_paise, e.misc_charge_paise, e.total_fare_paise,
        e.ride_charge_inr, e.misc_charge_inr, e.total_fare_inr,
        e.payment_method_raw, e.payment_method_clean,
        e.implied_speed_kmh, e.fare_per_km_inr,
        (e.is_speed_gt_60_kmh OR e.is_speed_low_lt_3_kmh) AS is_speed_implausible,
        e.is_speed_gt_60_kmh, e.is_speed_extreme_gt_100_kmh, e.is_speed_low_lt_3_kmh,
        e.is_self_loop_raw, e.is_self_loop_base_locality, e.is_cancelled_with_telemetry,
        e.is_payment_literal_nan, e.has_total_fare_float_drift,
        e.is_synthetic_suffix_source, e.is_synthetic_suffix_destination, e.is_fare_per_km_extreme,
        e.source_file_sha256, %(etl_run_id)s::UUID, NOW()
    FROM enriched e
    ON CONFLICT (ride_id) DO UPDATE SET
        services = EXCLUDED.services,
        service_line = EXCLUDED.service_line,
        is_parcel_service = EXCLUDED.is_parcel_service,
        ride_date = EXCLUDED.ride_date,
        ride_time = EXCLUDED.ride_time,
        ride_time_raw = EXCLUDED.ride_time_raw,
        ride_timestamp = EXCLUDED.ride_timestamp,
        year_month = EXCLUDED.year_month,
        is_complete_calendar_month = EXCLUDED.is_complete_calendar_month,
        day_of_week = EXCLUDED.day_of_week,
        day_of_week_num = EXCLUDED.day_of_week_num,
        is_weekend = EXCLUDED.is_weekend,
        hour_24 = EXCLUDED.hour_24,
        day_part = EXCLUDED.day_part,
        ride_status = EXCLUDED.ride_status,
        is_completed = EXCLUDED.is_completed,
        is_cancelled = EXCLUDED.is_cancelled,
        source_raw = EXCLUDED.source_raw,
        destination_raw = EXCLUDED.destination_raw,
        source_base_locality = EXCLUDED.source_base_locality,
        source_suffix = EXCLUDED.source_suffix,
        destination_base_locality = EXCLUDED.destination_base_locality,
        destination_suffix = EXCLUDED.destination_suffix,
        base_od_corridor = EXCLUDED.base_od_corridor,
        duration_min = EXCLUDED.duration_min,
        distance_km = EXCLUDED.distance_km,
        ride_charge_paise = EXCLUDED.ride_charge_paise,
        misc_charge_paise = EXCLUDED.misc_charge_paise,
        total_fare_paise = EXCLUDED.total_fare_paise,
        ride_charge_inr = EXCLUDED.ride_charge_inr,
        misc_charge_inr = EXCLUDED.misc_charge_inr,
        total_fare_inr = EXCLUDED.total_fare_inr,
        payment_method_raw = EXCLUDED.payment_method_raw,
        payment_method_clean = EXCLUDED.payment_method_clean,
        implied_speed_kmh = EXCLUDED.implied_speed_kmh,
        fare_per_km_inr = EXCLUDED.fare_per_km_inr,
        is_speed_implausible = EXCLUDED.is_speed_implausible,
        is_speed_gt_60_kmh = EXCLUDED.is_speed_gt_60_kmh,
        is_speed_extreme_gt_100_kmh = EXCLUDED.is_speed_extreme_gt_100_kmh,
        is_speed_low_lt_3_kmh = EXCLUDED.is_speed_low_lt_3_kmh,
        is_self_loop_raw = EXCLUDED.is_self_loop_raw,
        is_self_loop_base_locality = EXCLUDED.is_self_loop_base_locality,
        is_cancelled_with_telemetry = EXCLUDED.is_cancelled_with_telemetry,
        is_payment_literal_nan = EXCLUDED.is_payment_literal_nan,
        has_total_fare_float_drift = EXCLUDED.has_total_fare_float_drift,
        is_synthetic_suffix_source = EXCLUDED.is_synthetic_suffix_source,
        is_synthetic_suffix_destination = EXCLUDED.is_synthetic_suffix_destination,
        is_fare_per_km_extreme = EXCLUDED.is_fare_per_km_extreme,
        source_file_sha256 = EXCLUDED.source_file_sha256,
        etl_run_id = EXCLUDED.etl_run_id,
        transformed_at = NOW()
    WHERE (
        staging.rides_cleaned.source_file_sha256 IS DISTINCT FROM EXCLUDED.source_file_sha256
        OR staging.rides_cleaned.total_fare_paise IS DISTINCT FROM EXCLUDED.total_fare_paise
        OR staging.rides_cleaned.payment_method_clean IS DISTINCT FROM EXCLUDED.payment_method_clean
        OR staging.rides_cleaned.is_speed_implausible IS DISTINCT FROM EXCLUDED.is_speed_implausible
    )
    RETURNING (xmax = 0) AS inserted_flag
)
SELECT
    (SELECT COUNT(*) FROM raw.rides_source) AS rows_read,
    COUNT(*) FILTER (WHERE inserted_flag) AS rows_inserted,
    COUNT(*) FILTER (WHERE NOT inserted_flag) AS rows_updated
FROM upserted;
