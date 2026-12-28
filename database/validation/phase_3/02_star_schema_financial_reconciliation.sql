-- RapidoPulse Phase 3: Star Schema & Analytical Views Exact-Paise Financial Reconciliation
-- Verifies zero variance (0 paise) across staging, fact_rides, and every analytical SQL view.

WITH stg AS (
    SELECT
        COALESCE(SUM(total_fare_paise) FILTER (WHERE is_completed), 0) AS stg_gross_paise,
        COALESCE(SUM(ride_charge_paise) FILTER (WHERE is_completed), 0) AS stg_base_paise,
        COALESCE(SUM(misc_charge_paise) FILTER (WHERE is_completed), 0) AS stg_misc_paise
    FROM staging.rides_cleaned
),
fact AS (
    SELECT
        COALESCE(SUM(total_fare_paise), 0) AS fact_all_paise,
        COALESCE(SUM(total_fare_paise) FILTER (WHERE is_completed), 0) AS fact_gross_paise,
        COALESCE(SUM(base_ride_charge_paise) FILTER (WHERE is_completed), 0) AS fact_base_paise,
        COALESCE(SUM(misc_charge_paise) FILTER (WHERE is_completed), 0) AS fact_misc_paise,
        COALESCE(SUM(total_fare_paise) FILTER (WHERE is_cancelled), 0) AS fact_cancelled_paise
    FROM analytics.fact_rides
),
controls AS (
    SELECT 'P3-FIN-001' AS control_code, 'Staging completed gross paise vs fact_rides completed gross paise' AS control_name,
           s.stg_gross_paise AS lhs_paise, f.fact_gross_paise AS rhs_paise, 'Zero loss from staging to fact_rides.' AS notes
    FROM stg s, fact f
    UNION ALL
    SELECT 'P3-FIN-002', 'fact_rides base + misc paise vs fact_rides completed gross paise',
           (f.fact_base_paise + f.fact_misc_paise), f.fact_gross_paise, 'Exact component additivity in fact_rides.'
    FROM fact f
    UNION ALL
    SELECT 'P3-FIN-003', 'fact_rides all-booking paise vs completed-only paise (cancelled = 0)',
           f.fact_all_paise, f.fact_gross_paise, 'Zero fare leakage on 5,036 cancelled fact rows.'
    FROM fact f
    UNION ALL
    SELECT 'P3-FIN-004', 'vw_executive_ride_summary gross paise vs fact_rides',
           (SELECT gross_completed_booking_value_paise FROM analytics.vw_executive_ride_summary), f.fact_gross_paise, 'Executive view reconciliation.'
    FROM fact f
    UNION ALL
    SELECT 'P3-FIN-005', 'vw_service_line_performance (Passenger + Parcel) vs fact_rides',
           (SELECT SUM(gross_completed_booking_value_paise) FROM analytics.vw_service_line_performance), f.fact_gross_paise, 'Passenger + Parcel exact additivity.'
    FROM fact f
    UNION ALL
    SELECT 'P3-FIN-006', 'vw_service_category_performance (5 services) vs fact_rides',
           (SELECT SUM(gross_completed_booking_value_paise) FROM analytics.vw_service_category_performance), f.fact_gross_paise, 'Zero double counting across 5 services.'
    FROM fact f
    UNION ALL
    SELECT 'P3-FIN-007', 'vw_gross_completed_booking_value (Monthly x Service Line) vs fact_rides',
           (SELECT SUM(gross_completed_booking_value_paise) FROM analytics.vw_gross_completed_booking_value), f.fact_gross_paise, 'Exact monthly x service-line reconciliation.'
    FROM fact f
    UNION ALL
    SELECT 'P3-FIN-008', 'vw_payment_method_breakdown vs fact_rides',
           (SELECT SUM(gross_completed_booking_value_paise) FROM analytics.vw_payment_method_breakdown), f.fact_gross_paise, 'Exact payment rail reconciliation.'
    FROM fact f
    UNION ALL
    SELECT 'P3-FIN-009', 'vw_pickup_drop_locality_analysis (pickup sum & drop sum) vs fact_rides',
           (SELECT SUM(pickup_gross_booking_value_paise) FROM analytics.vw_pickup_drop_locality_analysis),
           (SELECT SUM(drop_gross_booking_value_paise) FROM analytics.vw_pickup_drop_locality_analysis),
           'Verifies fan-out-safe pickup and drop locality rollups both equal INR 24,612,983.05.'
    UNION ALL
    SELECT 'P3-FIN-010', 'vw_daily_ride_distribution vs vw_hourly_ride_distribution vs fact_rides',
           (SELECT SUM(gross_completed_booking_value_paise) FROM analytics.vw_daily_ride_distribution),
           (SELECT SUM(gross_completed_booking_value_paise) FROM analytics.vw_hourly_ride_distribution),
           'Confirms daily (61d) and hourly (24h) temporal views both reconcile to exact paise.'
)
SELECT
    control_code,
    control_name,
    lhs_paise,
    rhs_paise,
    ABS(lhs_paise - rhs_paise) AS diff_paise,
    (lhs_paise / 100.0)::NUMERIC(14,2) AS lhs_inr,
    (rhs_paise / 100.0)::NUMERIC(14,2) AS rhs_inr,
    CASE WHEN lhs_paise = rhs_paise AND lhs_paise = 2461298305 THEN 'PASS' ELSE 'FAIL' END AS status,
    notes
FROM controls
ORDER BY control_code;
