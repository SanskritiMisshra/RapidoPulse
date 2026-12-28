-- RapidoPulse Phase 3: Documented Analytical SQL Views (analytics schema)
-- All views respect the 1-row-per-ride_id fact grain, prevent fan-out/double counting,
-- preserve all 50,000 bookings, and strictly use Gross Completed Booking Value (Assumed INR) —
-- NEVER unsupported terms like net revenue, profit, commission, or take rate.

-- 1. Executive Ride Summary (1-row KPI summary)
CREATE OR REPLACE VIEW analytics.vw_executive_ride_summary AS
SELECT
    COUNT(*) AS total_bookings,
    COUNT(*) FILTER (WHERE f.is_completed) AS completed_bookings,
    COUNT(*) FILTER (WHERE f.is_cancelled) AS cancelled_bookings,
    ROUND(100.0 * COUNT(*) FILTER (WHERE f.is_completed) / NULLIF(COUNT(*), 0), 2) AS completion_rate_pct,
    ROUND(100.0 * COUNT(*) FILTER (WHERE f.is_cancelled) / NULLIF(COUNT(*), 0), 2) AS cancellation_rate_pct,
    COALESCE(SUM(f.total_fare_paise), 0) AS total_recorded_fare_paise,
    ROUND(COALESCE(SUM(f.total_fare_paise), 0) / 100.0, 2)::NUMERIC(14,2) AS total_recorded_fare_inr,
    COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) AS gross_completed_booking_value_paise,
    ROUND(COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) / 100.0, 2)::NUMERIC(14,2) AS gross_completed_booking_value_inr,
    COALESCE(SUM(f.base_ride_charge_paise) FILTER (WHERE f.is_completed), 0) AS completed_base_ride_charge_paise,
    ROUND(COALESCE(SUM(f.base_ride_charge_paise) FILTER (WHERE f.is_completed), 0) / 100.0, 2)::NUMERIC(14,2) AS completed_base_ride_charge_inr,
    COALESCE(SUM(f.misc_charge_paise) FILTER (WHERE f.is_completed), 0) AS completed_misc_charge_paise,
    ROUND(COALESCE(SUM(f.misc_charge_paise) FILTER (WHERE f.is_completed), 0) / 100.0, 2)::NUMERIC(14,2) AS completed_misc_charge_inr,
    COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_cancelled), 0) AS cancelled_recorded_fare_paise,
    ROUND(
        (COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) / 100.0)
        / NULLIF(COUNT(*) FILTER (WHERE f.is_completed), 0),
        2
    )::NUMERIC(10,2) AS avg_completed_fare_inr,
    ROUND(AVG(f.distance_km) FILTER (WHERE f.is_completed), 2)::NUMERIC(8,2) AS avg_completed_distance_km,
    ROUND(AVG(f.duration_min) FILTER (WHERE f.is_completed), 2)::NUMERIC(8,2) AS avg_completed_duration_min,
    COUNT(*) FILTER (WHERE NOT f.is_parcel_service) AS passenger_mobility_bookings,
    COUNT(*) FILTER (WHERE f.is_parcel_service) AS parcel_logistics_bookings,
    MIN(d.actual_date) AS earliest_ride_date,
    MAX(d.actual_date) AS latest_ride_date,
    COUNT(DISTINCT d.actual_date) AS distinct_calendar_days
FROM analytics.fact_rides f
INNER JOIN analytics.dim_date d ON d.date_key = f.date_key;

COMMENT ON VIEW analytics.vw_executive_ride_summary IS 'Executive 1-row KPI summary over all 50,000 bookings. Monetary figures represent Gross Completed Booking Value (Assumed INR), NOT Rapido net revenue.';

-- 2. Completed and Cancelled Ride Metrics
CREATE OR REPLACE VIEW analytics.vw_completed_vs_cancelled_metrics AS
WITH totals AS (
    SELECT COUNT(*) AS grand_total_bookings FROM analytics.fact_rides
)
SELECT
    st.status_key,
    st.original_status,
    st.display_status,
    st.is_completed,
    st.is_cancelled,
    COUNT(f.ride_id) AS booking_count,
    ROUND(100.0 * COUNT(f.ride_id) / NULLIF(t.grand_total_bookings, 0), 2) AS booking_share_pct,
    COALESCE(SUM(f.total_fare_paise), 0) AS recorded_fare_paise,
    ROUND(COALESCE(SUM(f.total_fare_paise), 0) / 100.0, 2)::NUMERIC(14,2) AS recorded_fare_inr,
    ROUND(
        (COALESCE(SUM(f.total_fare_paise), 0) / 100.0) / NULLIF(COUNT(f.ride_id), 0),
        2
    )::NUMERIC(10,2) AS avg_recorded_fare_per_booking_inr,
    ROUND(AVG(f.distance_km), 2)::NUMERIC(8,2) AS avg_distance_km,
    ROUND(AVG(f.duration_min), 2)::NUMERIC(8,2) AS avg_duration_min,
    COUNT(*) FILTER (WHERE f.is_cancelled_with_telemetry) AS cancelled_with_telemetry_count,
    COUNT(*) FILTER (WHERE f.is_speed_gt_60_kmh) AS speed_gt_60_kmh_count
FROM analytics.fact_rides f
INNER JOIN analytics.dim_ride_status st ON st.status_key = f.status_key
CROSS JOIN totals t
GROUP BY st.status_key, st.original_status, st.display_status, st.is_completed, st.is_cancelled, t.grand_total_bookings
ORDER BY st.status_key;

COMMENT ON VIEW analytics.vw_completed_vs_cancelled_metrics IS 'Completed vs cancelled booking volume, gross recorded fare (zero on cancelled), and telemetry comparisons.';

-- 3. Service-Line Performance (Passenger Mobility vs Parcel Logistics)
CREATE OR REPLACE VIEW analytics.vw_service_line_performance AS
WITH totals AS (
    SELECT
        COUNT(*) AS all_bookings,
        COALESCE(SUM(total_fare_paise) FILTER (WHERE is_completed), 0) AS all_gross_paise
    FROM analytics.fact_rides
)
SELECT
    s.service_line,
    s.is_parcel_service,
    COUNT(f.ride_id) AS total_bookings,
    ROUND(100.0 * COUNT(f.ride_id) / NULLIF(t.all_bookings, 0), 2) AS booking_share_pct,
    COUNT(*) FILTER (WHERE f.is_completed) AS completed_bookings,
    COUNT(*) FILTER (WHERE f.is_cancelled) AS cancelled_bookings,
    ROUND(100.0 * COUNT(*) FILTER (WHERE f.is_completed) / NULLIF(COUNT(f.ride_id), 0), 2) AS completion_rate_pct,
    ROUND(100.0 * COUNT(*) FILTER (WHERE f.is_cancelled) / NULLIF(COUNT(f.ride_id), 0), 2) AS cancellation_rate_pct,
    COALESCE(SUM(f.base_ride_charge_paise) FILTER (WHERE f.is_completed), 0) AS base_ride_charge_paise,
    ROUND(COALESCE(SUM(f.base_ride_charge_paise) FILTER (WHERE f.is_completed), 0) / 100.0, 2)::NUMERIC(14,2) AS base_ride_charge_inr,
    COALESCE(SUM(f.misc_charge_paise) FILTER (WHERE f.is_completed), 0) AS misc_charge_paise,
    ROUND(COALESCE(SUM(f.misc_charge_paise) FILTER (WHERE f.is_completed), 0) / 100.0, 2)::NUMERIC(14,2) AS misc_charge_inr,
    COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) AS gross_completed_booking_value_paise,
    ROUND(COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) / 100.0, 2)::NUMERIC(14,2) AS gross_completed_booking_value_inr,
    ROUND(
        100.0 * COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) / NULLIF(t.all_gross_paise, 0),
        2
    ) AS gross_booking_value_share_pct,
    ROUND(
        (COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) / 100.0)
        / NULLIF(COUNT(*) FILTER (WHERE f.is_completed), 0),
        2
    )::NUMERIC(10,2) AS avg_completed_fare_inr,
    ROUND(AVG(f.distance_km) FILTER (WHERE f.is_completed), 2)::NUMERIC(8,2) AS avg_completed_distance_km,
    ROUND(AVG(f.duration_min) FILTER (WHERE f.is_completed), 2)::NUMERIC(8,2) AS avg_completed_duration_min
FROM analytics.fact_rides f
INNER JOIN analytics.dim_service s ON s.service_key = f.service_key
CROSS JOIN totals t
GROUP BY s.service_line, s.is_parcel_service, t.all_bookings, t.all_gross_paise
ORDER BY total_bookings DESC;

COMMENT ON VIEW analytics.vw_service_line_performance IS 'Passenger Mobility vs Parcel Logistics rollup preserving exact gross completed booking value additivity.';

-- 4. Service-Category Performance (5 exact source service categories)
CREATE OR REPLACE VIEW analytics.vw_service_category_performance AS
WITH totals AS (
    SELECT
        COUNT(*) AS all_bookings,
        COALESCE(SUM(total_fare_paise) FILTER (WHERE is_completed), 0) AS all_gross_paise
    FROM analytics.fact_rides
)
SELECT
    s.service_key,
    s.original_service_name,
    s.display_name,
    s.service_line,
    COUNT(f.ride_id) AS total_bookings,
    ROUND(100.0 * COUNT(f.ride_id) / NULLIF(t.all_bookings, 0), 2) AS booking_share_pct,
    COUNT(*) FILTER (WHERE f.is_completed) AS completed_bookings,
    COUNT(*) FILTER (WHERE f.is_cancelled) AS cancelled_bookings,
    ROUND(100.0 * COUNT(*) FILTER (WHERE f.is_completed) / NULLIF(COUNT(f.ride_id), 0), 2) AS completion_rate_pct,
    ROUND(100.0 * COUNT(*) FILTER (WHERE f.is_cancelled) / NULLIF(COUNT(f.ride_id), 0), 2) AS cancellation_rate_pct,
    COALESCE(SUM(f.base_ride_charge_paise) FILTER (WHERE f.is_completed), 0) AS base_ride_charge_paise,
    COALESCE(SUM(f.misc_charge_paise) FILTER (WHERE f.is_completed), 0) AS misc_charge_paise,
    COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) AS gross_completed_booking_value_paise,
    ROUND(COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) / 100.0, 2)::NUMERIC(14,2) AS gross_completed_booking_value_inr,
    ROUND(
        100.0 * COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) / NULLIF(t.all_gross_paise, 0),
        2
    ) AS gross_booking_value_share_pct,
    ROUND(
        (COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) / 100.0)
        / NULLIF(COUNT(*) FILTER (WHERE f.is_completed), 0),
        2
    )::NUMERIC(10,2) AS avg_completed_fare_inr,
    ROUND(AVG(f.distance_km) FILTER (WHERE f.is_completed), 2)::NUMERIC(8,2) AS avg_completed_distance_km,
    ROUND(AVG(f.duration_min) FILTER (WHERE f.is_completed), 2)::NUMERIC(8,2) AS avg_completed_duration_min,
    ROUND(100.0 * COUNT(*) FILTER (WHERE f.is_speed_gt_60_kmh) / NULLIF(COUNT(f.ride_id), 0), 2) AS speed_gt_60_kmh_pct
FROM analytics.fact_rides f
INNER JOIN analytics.dim_service s ON s.service_key = f.service_key
CROSS JOIN totals t
GROUP BY s.service_key, s.original_service_name, s.display_name, s.service_line, t.all_bookings, t.all_gross_paise
ORDER BY total_bookings DESC;

COMMENT ON VIEW analytics.vw_service_category_performance IS 'Service-level KPI comparison across all 5 source categories (bike, auto, cab economy, parcel, bike lite).';

-- 5. Gross Completed Booking Value (Monthly x Service Line with Complete vs Partial Month Normalization)
CREATE OR REPLACE VIEW analytics.vw_gross_completed_booking_value AS
SELECT
    d.year_month,
    d.month_name,
    d.is_complete_month,
    d.month_completeness_label,
    COUNT(DISTINCT d.actual_date) AS observed_active_days,
    s.service_line,
    COUNT(f.ride_id) AS total_bookings,
    COUNT(*) FILTER (WHERE f.is_completed) AS completed_bookings,
    COUNT(*) FILTER (WHERE f.is_cancelled) AS cancelled_bookings,
    COALESCE(SUM(f.base_ride_charge_paise) FILTER (WHERE f.is_completed), 0) AS base_ride_charge_paise,
    ROUND(COALESCE(SUM(f.base_ride_charge_paise) FILTER (WHERE f.is_completed), 0) / 100.0, 2)::NUMERIC(14,2) AS base_ride_charge_inr,
    COALESCE(SUM(f.misc_charge_paise) FILTER (WHERE f.is_completed), 0) AS misc_charge_paise,
    ROUND(COALESCE(SUM(f.misc_charge_paise) FILTER (WHERE f.is_completed), 0) / 100.0, 2)::NUMERIC(14,2) AS misc_charge_inr,
    COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) AS gross_completed_booking_value_paise,
    ROUND(COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) / 100.0, 2)::NUMERIC(14,2) AS gross_completed_booking_value_inr,
    ROUND(
        (COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) / 100.0)
        / NULLIF(COUNT(DISTINCT d.actual_date), 0),
        2
    )::NUMERIC(12,2) AS avg_gross_booking_value_per_active_day_inr,
    ROUND(
        (COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) / 100.0)
        / NULLIF(COUNT(*) FILTER (WHERE f.is_completed), 0),
        2
    )::NUMERIC(10,2) AS avg_completed_fare_inr
FROM analytics.fact_rides f
INNER JOIN analytics.dim_date d ON d.date_key = f.date_key
INNER JOIN analytics.dim_service s ON s.service_key = f.service_key
GROUP BY d.year_month, d.month_name, d.is_complete_month, d.month_completeness_label, s.service_line
ORDER BY d.year_month, s.service_line;

COMMENT ON VIEW analytics.vw_gross_completed_booking_value IS 'Monthly x service-line Gross Completed Booking Value (Assumed INR — NOT Rapido net revenue) with active-day normalization for partial June/August boundary months.';

-- 6. Payment-Method Breakdown (4 digital rails + Not Applicable (Cancelled); Cash/Card absent in source)
CREATE OR REPLACE VIEW analytics.vw_payment_method_breakdown AS
WITH totals AS (
    SELECT
        COUNT(*) AS all_bookings,
        COUNT(*) FILTER (WHERE is_completed) AS completed_bookings,
        COALESCE(SUM(total_fare_paise) FILTER (WHERE is_completed), 0) AS all_gross_paise
    FROM analytics.fact_rides
)
SELECT
    p.payment_method_key,
    p.payment_method_clean,
    p.payment_channel_group,
    p.is_applicable_payment,
    COUNT(f.ride_id) AS total_bookings,
    ROUND(100.0 * COUNT(f.ride_id) / NULLIF(t.all_bookings, 0), 2) AS share_of_all_bookings_pct,
    COUNT(*) FILTER (WHERE f.is_completed) AS completed_bookings,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE f.is_completed) / NULLIF(t.completed_bookings, 0),
        2
    ) AS share_of_completed_bookings_pct,
    COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) AS gross_completed_booking_value_paise,
    ROUND(COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) / 100.0, 2)::NUMERIC(14,2) AS gross_completed_booking_value_inr,
    ROUND(
        100.0 * COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) / NULLIF(t.all_gross_paise, 0),
        2
    ) AS gross_booking_value_share_pct,
    ROUND(
        (COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) / 100.0)
        / NULLIF(COUNT(*) FILTER (WHERE f.is_completed), 0),
        2
    )::NUMERIC(10,2) AS avg_completed_fare_inr
FROM analytics.fact_rides f
INNER JOIN analytics.dim_payment_method p ON p.payment_method_key = f.payment_method_key
CROSS JOIN totals t
GROUP BY
    p.payment_method_key, p.payment_method_clean, p.payment_channel_group, p.is_applicable_payment,
    t.all_bookings, t.completed_bookings, t.all_gross_paise
ORDER BY p.is_applicable_payment DESC, total_bookings DESC;

COMMENT ON VIEW analytics.vw_payment_method_breakdown IS 'Payment rail distribution across 4 observed digital methods plus Not Applicable (Cancelled). Cash and Credit/Debit Card are absent in source and not fabricated.';

-- 7. Pickup and Drop Locality Analysis (Role-Playing Derived Base Locality — Fan-Out Safe via Pre-Aggregated CTEs)
CREATE OR REPLACE VIEW analytics.vw_pickup_drop_locality_analysis AS
WITH pickup_agg AS (
    SELECT
        l.derived_base_locality,
        BOOL_OR(l.is_duplicate_generator_base_locality) AS is_duplicate_generator_base_locality,
        COUNT(f.ride_id) AS pickup_bookings,
        COUNT(*) FILTER (WHERE f.is_completed) AS completed_pickups,
        COUNT(*) FILTER (WHERE f.is_cancelled) AS cancelled_pickups,
        COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) AS pickup_gross_booking_value_paise,
        ROUND(AVG(f.distance_km) FILTER (WHERE f.is_completed), 2)::NUMERIC(8,2) AS avg_completed_pickup_distance_km
    FROM analytics.fact_rides f
    INNER JOIN analytics.dim_location l ON l.location_key = f.pickup_location_key
    GROUP BY l.derived_base_locality
),
drop_agg AS (
    SELECT
        l.derived_base_locality,
        COUNT(f.ride_id) AS drop_bookings,
        COUNT(*) FILTER (WHERE f.is_completed) AS completed_drops,
        COUNT(*) FILTER (WHERE f.is_cancelled) AS cancelled_drops,
        COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) AS drop_gross_booking_value_paise
    FROM analytics.fact_rides f
    INNER JOIN analytics.dim_location l ON l.location_key = f.drop_location_key
    GROUP BY l.derived_base_locality
)
SELECT
    COALESCE(p.derived_base_locality, d.derived_base_locality) AS derived_base_locality,
    COALESCE(p.is_duplicate_generator_base_locality, FALSE) AS is_duplicate_generator_base_locality,
    COALESCE(p.pickup_bookings, 0) AS pickup_bookings,
    COALESCE(d.drop_bookings, 0) AS drop_bookings,
    (COALESCE(p.pickup_bookings, 0) + COALESCE(d.drop_bookings, 0)) AS total_touchpoints,
    (COALESCE(p.pickup_bookings, 0) - COALESCE(d.drop_bookings, 0)) AS net_pickup_minus_drop,
    COALESCE(p.completed_pickups, 0) AS completed_pickups,
    ROUND(100.0 * COALESCE(p.cancelled_pickups, 0) / NULLIF(COALESCE(p.pickup_bookings, 0), 0), 2) AS pickup_cancellation_rate_pct,
    COALESCE(p.pickup_gross_booking_value_paise, 0) AS pickup_gross_booking_value_paise,
    ROUND(COALESCE(p.pickup_gross_booking_value_paise, 0) / 100.0, 2)::NUMERIC(14,2) AS pickup_gross_booking_value_inr,
    COALESCE(d.drop_gross_booking_value_paise, 0) AS drop_gross_booking_value_paise,
    ROUND(COALESCE(d.drop_gross_booking_value_paise, 0) / 100.0, 2)::NUMERIC(14,2) AS drop_gross_booking_value_inr,
    p.avg_completed_pickup_distance_km
FROM pickup_agg p
FULL OUTER JOIN drop_agg d ON d.derived_base_locality = p.derived_base_locality
ORDER BY total_touchpoints DESC, derived_base_locality ASC;

COMMENT ON VIEW analytics.vw_pickup_drop_locality_analysis IS 'Fan-out-safe pickup vs drop locality rollup across 152 derived base Bangalore localities (no GPS coordinates). Explicitly flags the 7 generator-duplicated localities (~2x volume artifact).';

-- 8A. Daily Ride Distribution (61 Calendar Days with Complete vs Partial Month Flags)
CREATE OR REPLACE VIEW analytics.vw_daily_ride_distribution AS
SELECT
    d.date_key,
    d.actual_date,
    d.year_month,
    d.month_name,
    d.is_complete_month,
    d.month_completeness_label,
    d.day_of_week_num,
    d.day_name,
    d.is_weekend,
    d.iso_week_num,
    COUNT(f.ride_id) AS total_bookings,
    COUNT(*) FILTER (WHERE f.is_completed) AS completed_bookings,
    COUNT(*) FILTER (WHERE f.is_cancelled) AS cancelled_bookings,
    ROUND(100.0 * COUNT(*) FILTER (WHERE f.is_cancelled) / NULLIF(COUNT(f.ride_id), 0), 2) AS cancellation_rate_pct,
    COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) AS gross_completed_booking_value_paise,
    ROUND(COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) / 100.0, 2)::NUMERIC(14,2) AS gross_completed_booking_value_inr
FROM analytics.dim_date d
LEFT JOIN analytics.fact_rides f ON f.date_key = d.date_key
GROUP BY
    d.date_key, d.actual_date, d.year_month, d.month_name,
    d.is_complete_month, d.month_completeness_label,
    d.day_of_week_num, d.day_name, d.is_weekend, d.iso_week_num
ORDER BY d.actual_date;

COMMENT ON VIEW analytics.vw_daily_ride_distribution IS 'Daily ride volume and Gross Completed Booking Value across all 61 dates with complete-month and weekend flags.';

-- 8B. Hourly Ride Distribution (24 Hours, Neutral Clock Blocks — No Fake Peak Claims)
CREATE OR REPLACE VIEW analytics.vw_hourly_ride_distribution AS
WITH totals AS (
    SELECT COUNT(*) AS all_bookings FROM analytics.fact_rides
)
SELECT
    t.hour_24,
    t.hour_bucket,
    t.time_of_day_classification,
    COUNT(f.ride_id) AS total_bookings,
    ROUND(100.0 * COUNT(f.ride_id) / NULLIF(tot.all_bookings, 0), 2) AS hourly_booking_share_pct,
    COUNT(*) FILTER (WHERE f.is_completed) AS completed_bookings,
    COUNT(*) FILTER (WHERE f.is_cancelled) AS cancelled_bookings,
    ROUND(100.0 * COUNT(*) FILTER (WHERE f.is_cancelled) / NULLIF(COUNT(f.ride_id), 0), 2) AS cancellation_rate_pct,
    COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) AS gross_completed_booking_value_paise,
    ROUND(COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) / 100.0, 2)::NUMERIC(14,2) AS gross_completed_booking_value_inr
FROM analytics.dim_time t
LEFT JOIN analytics.fact_rides f ON f.time_key = t.time_key
CROSS JOIN totals tot
GROUP BY t.hour_24, t.hour_bucket, t.time_of_day_classification, tot.all_bookings
ORDER BY t.hour_24;

COMMENT ON VIEW analytics.vw_hourly_ride_distribution IS 'Hourly ride volume (00-23) with neutral clock-block classification. Statistically flat synthetic distribution (chi2 p=0.455); do not infer real Bangalore rush hours.';

-- 9. Data-Quality Monitoring (All 12 Non-Destructive Quality Flags from fact_rides)
CREATE OR REPLACE VIEW analytics.vw_data_quality_monitoring AS
WITH totals AS (
    SELECT
        COUNT(*) AS all_rows,
        COUNT(*) FILTER (WHERE is_completed) AS completed_rows,
        COUNT(*) FILTER (WHERE is_cancelled) AS cancelled_rows
    FROM analytics.fact_rides
),
metrics AS (
    SELECT 'DQF-01' AS flag_code, 'is_speed_implausible' AS flag_column, 'HIGH' AS severity,
           COUNT(*) FILTER (WHERE is_speed_implausible) AS flagged_rows,
           (SELECT all_rows FROM totals) AS denominator_rows,
           'Implied average speed > 60 km/h or < 3 km/h (exact decimal algebra).' AS rule_definition
    FROM analytics.fact_rides
    UNION ALL
    SELECT 'DQF-02', 'is_speed_gt_60_kmh', 'HIGH',
           COUNT(*) FILTER (WHERE is_speed_gt_60_kmh), (SELECT all_rows FROM totals),
           'Implied average urban speed strictly > 60 km/h (distance_km * 60 > duration_min * 60).'
    FROM analytics.fact_rides
    UNION ALL
    SELECT 'DQF-03', 'is_speed_extreme_gt_100_kmh', 'HIGH',
           COUNT(*) FILTER (WHERE is_speed_extreme_gt_100_kmh), (SELECT all_rows FROM totals),
           'Physically impossible urban speed strictly > 100 km/h (max 299.82 km/h).'
    FROM analytics.fact_rides
    UNION ALL
    SELECT 'DQF-04', 'is_speed_low_lt_3_kmh', 'MEDIUM',
           COUNT(*) FILTER (WHERE is_speed_low_lt_3_kmh), (SELECT all_rows FROM totals),
           'Implied average speed strictly < 3 km/h (exact decimal algebra).'
    FROM analytics.fact_rides
    UNION ALL
    SELECT 'DQF-05', 'is_self_loop_raw', 'MEDIUM',
           COUNT(*) FILTER (WHERE is_self_loop_raw), (SELECT all_rows FROM totals),
           'Exact pickup_location_key = drop_location_key (source_raw = destination_raw).'
    FROM analytics.fact_rides
    UNION ALL
    SELECT 'DQF-06', 'is_self_loop_base_locality', 'LOW',
           COUNT(*) FILTER (WHERE is_self_loop_base_locality), (SELECT all_rows FROM totals),
           'Intra-locality trip where pickup and drop share the same derived base Bangalore locality.'
    FROM analytics.fact_rides
    UNION ALL
    SELECT 'DQF-07', 'is_cancelled_with_telemetry', 'HIGH',
           COUNT(*) FILTER (WHERE is_cancelled_with_telemetry), (SELECT cancelled_rows FROM totals),
           'Cancelled booking carrying populated distance_km and duration_min.'
    FROM analytics.fact_rides
    UNION ALL
    SELECT 'DQF-08', 'is_payment_literal_nan', 'MEDIUM',
           COUNT(*) FILTER (WHERE is_payment_literal_nan), (SELECT all_rows FROM totals),
           'Raw CSV payment_method stored literal string "nan"; normalized in dim_payment_method.'
    FROM analytics.fact_rides
    UNION ALL
    SELECT 'DQF-09', 'has_total_fare_float_drift', 'LOW',
           COUNT(*) FILTER (WHERE has_total_fare_float_drift), (SELECT completed_rows FROM totals),
           'Raw CSV total_fare had >2 decimal IEEE 754 drift; normalized to exact paise/NUMERIC(10,2).'
    FROM analytics.fact_rides
    UNION ALL
    SELECT 'DQF-10', 'is_synthetic_suffix_source', 'HIGH',
           COUNT(*) FILTER (WHERE is_synthetic_suffix_source), (SELECT all_rows FROM totals),
           'Pickup locality string ends with a fictional non-Bangalore suffix (Harbor, Cove, Dam, Mews, etc.).'
    FROM analytics.fact_rides
    UNION ALL
    SELECT 'DQF-11', 'is_synthetic_suffix_destination', 'HIGH',
           COUNT(*) FILTER (WHERE is_synthetic_suffix_destination), (SELECT all_rows FROM totals),
           'Drop locality string ends with a fictional non-Bangalore suffix.'
    FROM analytics.fact_rides
    UNION ALL
    SELECT 'DQF-12', 'is_fare_per_km_extreme', 'HIGH',
           COUNT(*) FILTER (WHERE is_fare_per_km_extreme), (SELECT completed_rows FROM totals),
           'Completed ride with implied fare/km > INR 100/km or < INR 5/km.'
    FROM analytics.fact_rides
)
SELECT
    flag_code,
    flag_column,
    severity,
    flagged_rows,
    denominator_rows,
    ROUND(100.0 * flagged_rows / NULLIF(denominator_rows, 0), 2) AS flagged_pct,
    'Retained (non-destructive boolean flag)' AS governance_treatment,
    rule_definition
FROM metrics
ORDER BY flag_code;

COMMENT ON VIEW analytics.vw_data_quality_monitoring IS 'Non-destructive quality flag monitor exposing all 12 staging/fact anomaly flags without dropping rows.';

-- Explicitly reinforce BI read-only SELECT privileges on all Phase 3 analytics tables & views
GRANT SELECT ON ALL TABLES IN SCHEMA analytics TO rapidopulse_bi_ro;
