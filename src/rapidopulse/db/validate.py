"""Independent PostgreSQL SQL validation, financial reconciliation, and RBAC permission verification."""

from __future__ import annotations

from typing import Any

import psycopg

from rapidopulse.db.config import VALIDATION_SQL_DIR, DatabaseSettings, connect_as, load_db_settings


def run_sql_validations_and_reconciliation(
    run_id: str,
    settings: DatabaseSettings | None = None,
) -> dict[str, Any]:
    """Execute independent SQL validation & financial reconciliation scripts and log to audit tables."""
    cfg = settings or load_db_settings()
    val_sql = (VALIDATION_SQL_DIR / "01_row_and_integrity_checks.sql").read_text(encoding="utf-8")
    fin_sql = (VALIDATION_SQL_DIR / "02_financial_reconciliation.sql").read_text(encoding="utf-8")

    validation_rows: list[dict[str, Any]] = []
    reconciliation_rows: list[dict[str, Any]] = []

    with connect_as("etl", cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(val_sql)
            cols = [d.name for d in cur.description]
            for tup in cur.fetchall():
                rec = dict(zip(cols, tup))
                validation_rows.append(rec)
                cur.execute(
                    """
                    INSERT INTO audit.etl_validation_results (
                        run_id, check_code, check_name, severity, status,
                        expected_value, actual_value, details
                    ) VALUES (%s::UUID, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        run_id,
                        rec["check_code"],
                        rec["check_name"],
                        rec["severity"],
                        rec["status"],
                        rec["expected_value"],
                        rec["actual_value"],
                        rec["details"],
                    ),
                )

            cur.execute(fin_sql)
            fcols = [d.name for d in cur.description]
            for tup in cur.fetchall():
                rec = dict(zip(fcols, tup))
                rec["lhs_paise"] = int(rec["lhs_paise"])
                rec["rhs_paise"] = int(rec["rhs_paise"])
                rec["diff_paise"] = int(rec["diff_paise"])
                rec["lhs_inr"] = float(rec["lhs_inr"])
                rec["rhs_inr"] = float(rec["rhs_inr"])
                reconciliation_rows.append(rec)
                cur.execute(
                    """
                    INSERT INTO audit.financial_reconciliation (
                        run_id, control_code, control_name,
                        lhs_paise, rhs_paise, diff_paise, lhs_inr, rhs_inr, status, notes
                    ) VALUES (%s::UUID, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        run_id,
                        rec["control_code"],
                        rec["control_name"],
                        rec["lhs_paise"],
                        rec["rhs_paise"],
                        rec["diff_paise"],
                        rec["lhs_inr"],
                        rec["rhs_inr"],
                        rec["status"],
                        rec["notes"],
                    ),
                )
        conn.commit()

    # Independently query headline Postgres summary metrics to cross-check Phase 1
    with connect_as("admin", cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    COUNT(*) AS total_bookings,
                    COUNT(*) FILTER (WHERE is_completed) AS completed_bookings,
                    COUNT(*) FILTER (WHERE is_cancelled) AS cancelled_bookings,
                    SUM(ride_charge_paise) FILTER (WHERE is_completed) AS base_paise,
                    SUM(misc_charge_paise) FILTER (WHERE is_completed) AS misc_paise,
                    SUM(total_fare_paise) FILTER (WHERE is_completed) AS completed_gross_paise,
                    COALESCE(SUM(total_fare_paise) FILTER (WHERE is_cancelled), 0) AS cancelled_fare_paise,
                    SUM(total_fare_paise) FILTER (WHERE is_completed AND service_line = 'Passenger Mobility') AS passenger_paise,
                    SUM(total_fare_paise) FILTER (WHERE is_completed AND service_line = 'Parcel Logistics') AS parcel_paise,
                    COUNT(*) FILTER (WHERE is_speed_gt_60_kmh) AS speed_gt60,
                    COUNT(*) FILTER (WHERE is_speed_extreme_gt_100_kmh) AS speed_gt100,
                    COUNT(*) FILTER (WHERE is_speed_low_lt_3_kmh) AS speed_lt3,
                    COUNT(*) FILTER (WHERE is_speed_implausible) AS speed_implausible,
                    COUNT(*) FILTER (WHERE is_self_loop_raw) AS self_loop_raw,
                    COUNT(*) FILTER (WHERE is_self_loop_base_locality) AS self_loop_base,
                    COUNT(*) FILTER (WHERE is_cancelled_with_telemetry) AS cancelled_telemetry,
                    COUNT(*) FILTER (WHERE is_payment_literal_nan) AS payment_literal_nan,
                    COUNT(*) FILTER (WHERE has_total_fare_float_drift) AS total_fare_float_drift,
                    MIN(ride_date)::TEXT AS earliest_date,
                    MAX(ride_date)::TEXT AS latest_date,
                    COUNT(DISTINCT ride_date) AS distinct_dates
                FROM staging.rides_cleaned
                """
            )
            scols = [d.name for d in cur.description]
            pg_summary = dict(zip(scols, cur.fetchone()))

    return {
        "run_id": run_id,
        "validation_checks": validation_rows,
        "validation_failures": [r for r in validation_rows if r["status"] == "FAIL"],
        "validation_warnings": [r for r in validation_rows if r["status"] == "WARNING"],
        "financial_reconciliation": reconciliation_rows,
        "financial_failures": [r for r in reconciliation_rows if r["status"] == "FAIL"],
        "postgres_independent_summary": pg_summary,
    }


def verify_rbac_permissions(settings: DatabaseSettings | None = None) -> list[dict[str, Any]]:
    """Empirically verify least-privilege enforcement across rapidopulse_bi_ro and rapidopulse_etl."""
    cfg = settings or load_db_settings()
    checks: list[dict[str, Any]] = []

    def _expect_denied(role: str, check_code: str, description: str, statement: str) -> None:
        denied = False
        error_msg = ""
        with connect_as(role, cfg) as conn:
            try:
                with conn.cursor() as cur:
                    cur.execute(statement)
                conn.rollback()
            except psycopg.errors.InsufficientPrivilege as exc:
                denied = True
                error_msg = str(exc).splitlines()[0]
                conn.rollback()
            except Exception as exc:
                error_msg = f"Unexpected {type(exc).__name__}: {exc}"
                conn.rollback()
        checks.append(
            {
                "check_code": check_code,
                "role": role,
                "description": description,
                "expected": "DENIED (InsufficientPrivilege)",
                "actual": f"DENIED ({error_msg})" if denied else f"ALLOWED / UNEXPECTED ({error_msg})",
                "status": "PASS" if denied else "FAIL",
            }
        )

    def _expect_allowed(role: str, check_code: str, description: str, statement: str) -> None:
        allowed = False
        error_msg = ""
        with connect_as(role, cfg) as conn:
            try:
                with conn.cursor() as cur:
                    cur.execute(statement)
                    cur.fetchone()
                conn.rollback()
                allowed = True
            except Exception as exc:
                error_msg = f"{type(exc).__name__}: {exc}"
                conn.rollback()
        checks.append(
            {
                "check_code": check_code,
                "role": role,
                "description": description,
                "expected": "ALLOWED",
                "actual": "ALLOWED" if allowed else f"FAILED ({error_msg})",
                "status": "PASS" if allowed else "FAIL",
            }
        )

    # BI read-only role checks
    _expect_denied("bi_ro", "RBAC-01", "bi_ro cannot SELECT from raw.rides_source", "SELECT COUNT(*) FROM raw.rides_source")
    _expect_denied("bi_ro", "RBAC-02", "bi_ro cannot SELECT from staging.rides_cleaned", "SELECT COUNT(*) FROM staging.rides_cleaned")
    _expect_denied("bi_ro", "RBAC-03", "bi_ro cannot SELECT from audit.etl_runs", "SELECT COUNT(*) FROM audit.etl_runs")
    _expect_denied("bi_ro", "RBAC-04", "bi_ro cannot CREATE table in analytics", "CREATE TABLE analytics._rbac_probe (id INT)")
    _expect_allowed("bi_ro", "RBAC-05", "bi_ro has USAGE privilege on analytics schema", "SELECT has_schema_privilege('rapidopulse_bi_ro', 'analytics', 'USAGE') WHERE has_schema_privilege('rapidopulse_bi_ro', 'analytics', 'USAGE')")

    # ETL role immutability guards on raw & audit
    _expect_denied("etl", "RBAC-06", "etl cannot DELETE from raw.rides_source", "DELETE FROM raw.rides_source WHERE ride_id = 'RD0000000000000000'")
    _expect_denied("etl", "RBAC-07", "etl cannot UPDATE raw.rides_source", "UPDATE raw.rides_source SET services = 'bike' WHERE ride_id = 'RD0000000000000000'")
    _expect_denied("etl", "RBAC-08", "etl cannot DELETE from audit.etl_runs", "DELETE FROM audit.etl_runs WHERE 1 = 0")
    _expect_allowed("etl", "RBAC-09", "etl can SELECT from raw.rides_source and staging.rides_cleaned", "SELECT (SELECT COUNT(*) FROM raw.rides_source) + (SELECT COUNT(*) FROM staging.rides_cleaned)")

    return checks
