-- RapidoPulse Phase 3: Idempotent SQL Loader for analytics.fact_rides
-- Grain: 1 row per ride_id (all 50,000 staging rows preserved with exact NUMERIC/paise & 12 quality flags).

WITH upserted AS (
    INSERT INTO analytics.fact_rides (
        ride_id,
        date_key,
        time_key,
        service_key,
        status_key,
        payment_method_key,
        pickup_location_key,
        drop_location_key,
        distance_km,
        duration_min,
        implied_speed_kmh,
        fare_per_km_inr,
        base_ride_charge_inr,
        misc_charge_inr,
        total_recorded_fare_inr,
        base_ride_charge_paise,
        misc_charge_paise,
        total_fare_paise,
        is_completed,
        is_cancelled,
        is_parcel_service,
        is_speed_implausible,
        is_speed_gt_60_kmh,
        is_speed_extreme_gt_100_kmh,
        is_speed_low_lt_3_kmh,
        is_self_loop_raw,
        is_self_loop_base_locality,
        is_cancelled_with_telemetry,
        is_payment_literal_nan,
        has_total_fare_float_drift,
        is_synthetic_suffix_source,
        is_synthetic_suffix_destination,
        is_fare_per_km_extreme,
        source_file_sha256,
        etl_run_id,
        loaded_at
    )
    SELECT
        s.ride_id,
        dd.date_key,
        dt.time_key,
        ds.service_key,
        dst.status_key,
        dp.payment_method_key,
        dl_pick.location_key AS pickup_location_key,
        dl_drop.location_key AS drop_location_key,
        s.distance_km,
        s.duration_min,
        s.implied_speed_kmh,
        s.fare_per_km_inr,
        s.ride_charge_inr AS base_ride_charge_inr,
        s.misc_charge_inr,
        s.total_fare_inr AS total_recorded_fare_inr,
        s.ride_charge_paise AS base_ride_charge_paise,
        s.misc_charge_paise,
        s.total_fare_paise,
        s.is_completed,
        s.is_cancelled,
        s.is_parcel_service,
        s.is_speed_implausible,
        s.is_speed_gt_60_kmh,
        s.is_speed_extreme_gt_100_kmh,
        s.is_speed_low_lt_3_kmh,
        s.is_self_loop_raw,
        s.is_self_loop_base_locality,
        s.is_cancelled_with_telemetry,
        s.is_payment_literal_nan,
        s.has_total_fare_float_drift,
        s.is_synthetic_suffix_source,
        s.is_synthetic_suffix_destination,
        s.is_fare_per_km_extreme,
        s.source_file_sha256,
        %(etl_run_id)s::UUID,
        NOW()
    FROM staging.rides_cleaned s
    INNER JOIN analytics.dim_date dd
        ON dd.actual_date = s.ride_date
    INNER JOIN analytics.dim_time dt
        ON dt.hour_24 = s.hour_24
       AND dt.minute_of_hour = EXTRACT(MINUTE FROM s.ride_time)::SMALLINT
    INNER JOIN analytics.dim_service ds
        ON ds.original_service_name = s.services
    INNER JOIN analytics.dim_ride_status dst
        ON dst.original_status = s.ride_status
    INNER JOIN analytics.dim_payment_method dp
        ON dp.payment_method_clean = s.payment_method_clean
    INNER JOIN analytics.dim_location dl_pick
        ON dl_pick.original_locality_name = s.source_raw
    INNER JOIN analytics.dim_location dl_drop
        ON dl_drop.original_locality_name = s.destination_raw
    ON CONFLICT (ride_id) DO UPDATE SET
        date_key = EXCLUDED.date_key,
        time_key = EXCLUDED.time_key,
        service_key = EXCLUDED.service_key,
        status_key = EXCLUDED.status_key,
        payment_method_key = EXCLUDED.payment_method_key,
        pickup_location_key = EXCLUDED.pickup_location_key,
        drop_location_key = EXCLUDED.drop_location_key,
        distance_km = EXCLUDED.distance_km,
        duration_min = EXCLUDED.duration_min,
        implied_speed_kmh = EXCLUDED.implied_speed_kmh,
        fare_per_km_inr = EXCLUDED.fare_per_km_inr,
        base_ride_charge_inr = EXCLUDED.base_ride_charge_inr,
        misc_charge_inr = EXCLUDED.misc_charge_inr,
        total_recorded_fare_inr = EXCLUDED.total_recorded_fare_inr,
        base_ride_charge_paise = EXCLUDED.base_ride_charge_paise,
        misc_charge_paise = EXCLUDED.misc_charge_paise,
        total_fare_paise = EXCLUDED.total_fare_paise,
        is_completed = EXCLUDED.is_completed,
        is_cancelled = EXCLUDED.is_cancelled,
        is_parcel_service = EXCLUDED.is_parcel_service,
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
        loaded_at = NOW()
    WHERE (
        analytics.fact_rides.source_file_sha256 IS DISTINCT FROM EXCLUDED.source_file_sha256
        OR analytics.fact_rides.total_fare_paise IS DISTINCT FROM EXCLUDED.total_fare_paise
        OR analytics.fact_rides.status_key IS DISTINCT FROM EXCLUDED.status_key
        OR analytics.fact_rides.payment_method_key IS DISTINCT FROM EXCLUDED.payment_method_key
    )
    RETURNING (xmax = 0) AS inserted_flag
)
SELECT
    (SELECT COUNT(*) FROM staging.rides_cleaned) AS rows_read,
    COUNT(*) FILTER (WHERE inserted_flag) AS rows_inserted,
    COUNT(*) FILTER (WHERE NOT inserted_flag) AS rows_updated
FROM upserted;
