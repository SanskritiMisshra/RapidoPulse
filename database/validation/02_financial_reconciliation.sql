-- RapidoPulse Phase 2: Independent PostgreSQL Integer-Paise Financial Reconciliation
-- Reproduces and independently verifies every financial control directly from raw & staging tables.
-- All amounts represent Gross Completed Booking Value (Assumed INR) — NOT Rapido net revenue.

WITH raw_totals AS (
    SELECT
        COALESCE(SUM(ROUND(NULLIF(TRIM(ride_charge), '')::NUMERIC * 100)::BIGINT), 0) AS raw_base_paise,
        COALESCE(SUM(ROUND(NULLIF(TRIM(misc_charge), '')::NUMERIC * 100)::BIGINT), 0) AS raw_misc_paise,
        COALESCE(SUM(ROUND(NULLIF(TRIM(total_fare), '')::NUMERIC * 100)::BIGINT), 0) AS raw_total_paise,
        COALESCE(SUM(ROUND(NULLIF(TRIM(total_fare), '')::NUMERIC * 100)::BIGINT) FILTER (WHERE TRIM(ride_status) = 'cancelled'), 0) AS raw_cancelled_paise
    FROM raw.rides_source
),
stg_totals AS (
    SELECT
        COALESCE(SUM(ride_charge_paise), 0) AS stg_base_paise,
        COALESCE(SUM(misc_charge_paise), 0) AS stg_misc_paise,
        COALESCE(SUM(total_fare_paise), 0) AS stg_all_total_paise,
        COALESCE(SUM(total_fare_paise) FILTER (WHERE is_completed), 0) AS stg_completed_paise,
        COALESCE(SUM(total_fare_paise) FILTER (WHERE is_cancelled), 0) AS stg_cancelled_paise,
        COALESCE(SUM(total_fare_paise) FILTER (WHERE is_completed AND service_line = 'Passenger Mobility'), 0) AS stg_passenger_paise,
        COALESCE(SUM(total_fare_paise) FILTER (WHERE is_completed AND service_line = 'Parcel Logistics'), 0) AS stg_parcel_paise,
        COALESCE(SUM(ROUND(total_fare_inr * 100)::BIGINT), 0) AS stg_inr_col_as_paise
    FROM staging.rides_cleaned
),
svc_sum AS (
    SELECT COALESCE(SUM(svc_paise), 0) AS total_svc_paise
    FROM (
        SELECT services, SUM(total_fare_paise) AS svc_paise
        FROM staging.rides_cleaned
        WHERE is_completed
        GROUP BY services
    ) s
),
pay_sum AS (
    SELECT COALESCE(SUM(pm_paise), 0) AS total_pay_paise
    FROM (
        SELECT payment_method_clean, SUM(total_fare_paise) AS pm_paise
        FROM staging.rides_cleaned
        WHERE is_completed
        GROUP BY payment_method_clean
    ) p
),
mo_sum AS (
    SELECT COALESCE(SUM(m_paise), 0) AS total_mo_paise
    FROM (
        SELECT year_month, SUM(total_fare_paise) AS m_paise
        FROM staging.rides_cleaned
        WHERE is_completed
        GROUP BY year_month
    ) m
),
controls AS (
    SELECT
        'FIN-001' AS control_code,
        'Raw source total_fare vs Staging all-booking total_fare' AS control_name,
        r.raw_total_paise AS lhs_paise,
        s.stg_all_total_paise AS rhs_paise,
        'Independent raw-to-staging decimal/paise verification.' AS notes
    FROM raw_totals r, stg_totals s
    UNION ALL
    SELECT
        'FIN-002',
        'Staging base ride_charge + misc_charge vs completed total_fare',
        (s.stg_base_paise + s.stg_misc_paise),
        s.stg_completed_paise,
        'Component additive reconciliation in exact BIGINT paise.'
    FROM stg_totals s
    UNION ALL
    SELECT
        'FIN-003',
        'All-booking recorded fare vs completed-only gross booking value',
        s.stg_all_total_paise,
        s.stg_completed_paise,
        'Confirms zero fare leakage on all 5,036 cancelled bookings.'
    FROM stg_totals s
    UNION ALL
    SELECT
        'FIN-004',
        'Cancelled booking recorded fare equals zero paise',
        s.stg_cancelled_paise,
        0::BIGINT,
        'Reproduces Phase 1 zero-cancelled-fare finding directly in PostgreSQL.'
    FROM stg_totals s
    UNION ALL
    SELECT
        'FIN-005',
        'Passenger Mobility + Parcel Logistics vs Completed Gross Booking Value',
        (s.stg_passenger_paise + s.stg_parcel_paise),
        s.stg_completed_paise,
        'Verifies exact service-line additivity (Passenger 85.02% + Parcel 14.98%).'
    FROM stg_totals s
    UNION ALL
    SELECT
        'FIN-006',
        'Sum of 5 Service Categories vs Completed Gross Booking Value',
        sv.total_svc_paise,
        s.stg_completed_paise,
        'Cross-dimension service rollup reconciliation.'
    FROM svc_sum sv, stg_totals s
    UNION ALL
    SELECT
        'FIN-007',
        'Sum of 4 Digital Payment Rails vs Completed Gross Booking Value',
        pm.total_pay_paise,
        s.stg_completed_paise,
        'Cross-dimension payment rollup reconciliation (completed rides only).'
    FROM pay_sum pm, stg_totals s
    UNION ALL
    SELECT
        'FIN-008',
        'Sum of Monthly Rollups vs Completed Gross Booking Value',
        mo.total_mo_paise,
        s.stg_completed_paise,
        'Cross-dimension calendar month rollup reconciliation.'
    FROM mo_sum mo, stg_totals s
    UNION ALL
    SELECT
        'FIN-009',
        'NUMERIC(10,2) total_fare_inr vs BIGINT total_fare_paise parity',
        s.stg_inr_col_as_paise,
        s.stg_completed_paise,
        'Confirms zero rounding divergence between NUMERIC(10,2) and BIGINT paise columns.'
    FROM stg_totals s
)
SELECT
    control_code,
    control_name,
    lhs_paise,
    rhs_paise,
    ABS(lhs_paise - rhs_paise) AS diff_paise,
    (lhs_paise / 100.0)::NUMERIC(14,2) AS lhs_inr,
    (rhs_paise / 100.0)::NUMERIC(14,2) AS rhs_inr,
    CASE WHEN lhs_paise = rhs_paise THEN 'PASS' ELSE 'FAIL' END AS status,
    notes
FROM controls
ORDER BY control_code;
