"""Phase 3 star-schema integrity validation, exact-paise reconciliation, and BI read-only RBAC verification."""

from __future__ import annotations

from typing import Any

import psycopg

from rapidopulse.db.config import VALIDATION_SQL_DIR, DatabaseSettings, connect_as, load_db_settings

PHASE3_VAL_DIR = VALIDATION_SQL_DIR / "phase_3"

ANALYTICS_TABLES = [
    "dim_date",
    "dim_time",
    "dim_service",
    "dim_ride_status",
    "dim_payment_method",
    "dim_location",
    "fact_rides",
]

ANALYTICS_VIEWS = [
    "vw_executive_ride_summary",
    "vw_completed_vs_cancelled_metrics",
    "vw_service_line_performance",
    "vw_service_category_performance",
    "vw_gross_completed_booking_value",
    "vw_payment_method_breakdown",
    "vw_pickup_drop_locality_analysis",
    "vw_daily_ride_distribution",
    "vw_hourly_ride_distribution",
    "vw_data_quality_monitoring",
]


def run_phase3_validations(
    run_id: str,
    settings: DatabaseSettings | None = None,
) -> dict[str, Any]:
    """Run Phase 3 integrity & financial reconciliation SQL scripts and log results to audit.*."""
    cfg = settings or load_db_settings()
    int_sql = (PHASE3_VAL_DIR / "01_star_schema_integrity_checks.sql").read_text(encoding="utf-8")
    fin_sql = (PHASE3_VAL_DIR / "02_star_schema_financial_reconciliation.sql").read_text(encoding="utf-8")

    integrity_rows: list[dict[str, Any]] = []
    financial_rows: list[dict[str, Any]] = []

    with connect_as("etl", cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(int_sql)
            cols = [d.name for d in cur.description]
            for tup in cur.fetchall():
                rec = dict(zip(cols, tup))
                integrity_rows.append(rec)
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
                financial_rows.append(rec)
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

    # Fetch live analytical view snapshots via rapidopulse_bi_ro (proves BI read path end-to-end!)
    view_snapshots: dict[str, Any] = {}
    with connect_as("bi_ro", cfg) as conn, conn.cursor() as cur:
        for vname in ANALYTICS_VIEWS:
            cur.execute(f"SELECT * FROM analytics.{vname}")
            vcols = [d.name for d in cur.description]
            vrows = cur.fetchall()
            view_snapshots[vname] = {
                "row_count": len(vrows),
                "columns": vcols,
                "sample_rows": [dict(zip(vcols, r)) for r in vrows[:10]],
            }

    return {
        "run_id": run_id,
        "integrity_checks": integrity_rows,
        "integrity_failures": [r for r in integrity_rows if r["status"] == "FAIL"],
        "financial_reconciliation": financial_rows,
        "financial_failures": [r for r in financial_rows if r["status"] == "FAIL"],
        "bi_ro_view_snapshots": view_snapshots,
    }


def verify_phase3_bi_rbac(settings: DatabaseSettings | None = None) -> list[dict[str, Any]]:
    """Empirically verify rapidopulse_bi_ro can read all analytics objects and cannot write or touch raw/staging/audit."""
    cfg = settings or load_db_settings()
    checks: list[dict[str, Any]] = []

    def _check_allow(code: str, desc: str, stmt: str) -> None:
        ok = False
        detail = ""
        with connect_as("bi_ro", cfg) as conn:
            try:
                with conn.cursor() as cur:
                    cur.execute(stmt)
                    row = cur.fetchone()
                    detail = f"returned={row[0]}" if row else "ok"
                conn.rollback()
                ok = True
            except Exception as exc:
                detail = f"{type(exc).__name__}: {exc}"
                conn.rollback()
        checks.append({"check_code": code, "role": "bi_ro", "description": desc, "expected": "ALLOWED", "actual": detail, "status": "PASS" if ok else "FAIL"})

    def _check_deny(code: str, desc: str, stmt: str) -> None:
        denied = False
        detail = ""
        with connect_as("bi_ro", cfg) as conn:
            try:
                with conn.cursor() as cur:
                    cur.execute(stmt)
                conn.rollback()
                detail = "UNEXPECTEDLY ALLOWED"
            except psycopg.errors.InsufficientPrivilege as exc:
                denied = True
                detail = str(exc).splitlines()[0]
                conn.rollback()
            except Exception as exc:
                detail = f"Unexpected {type(exc).__name__}: {exc}"
                conn.rollback()
        checks.append({"check_code": code, "role": "bi_ro", "description": desc, "expected": "DENIED", "actual": detail, "status": "PASS" if denied else "FAIL"})

    # Allowed reads across all 7 analytics tables and 10 views
    for idx, tbl in enumerate(ANALYTICS_TABLES, start=1):
        _check_allow(f"P3-RBAC-T{idx:02d}", f"bi_ro can SELECT from analytics.{tbl}", f"SELECT COUNT(*) FROM analytics.{tbl}")
    for idx, vw in enumerate(ANALYTICS_VIEWS, start=1):
        _check_allow(f"P3-RBAC-V{idx:02d}", f"bi_ro can SELECT from analytics.{vw}", f"SELECT COUNT(*) FROM analytics.{vw}")

    # Denied writes on analytics
    _check_deny("P3-RBAC-W01", "bi_ro cannot INSERT into analytics.dim_service", "INSERT INTO analytics.dim_service VALUES (99, 'fake', 'Passenger Mobility', 'Fake', FALSE)")
    _check_deny("P3-RBAC-W02", "bi_ro cannot UPDATE analytics.fact_rides", "UPDATE analytics.fact_rides SET is_completed = FALSE WHERE ride_id = 'RD0000000000000000'")
    _check_deny("P3-RBAC-W03", "bi_ro cannot DELETE from analytics.fact_rides", "DELETE FROM analytics.fact_rides WHERE ride_id = 'RD0000000000000000'")
    _check_deny("P3-RBAC-W04", "bi_ro cannot CREATE table in analytics", "CREATE TABLE analytics._bi_ro_probe (id INT)")

    # Denied reads on raw, staging, audit
    _check_deny("P3-RBAC-D01", "bi_ro cannot SELECT from raw.rides_source", "SELECT COUNT(*) FROM raw.rides_source")
    _check_deny("P3-RBAC-D02", "bi_ro cannot SELECT from staging.rides_cleaned", "SELECT COUNT(*) FROM staging.rides_cleaned")
    _check_deny("P3-RBAC-D03", "bi_ro cannot SELECT from audit.etl_runs", "SELECT COUNT(*) FROM audit.etl_runs")

    return checks
