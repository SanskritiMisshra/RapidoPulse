"""Phase 3 dimensional star schema, analytical view, financial reconciliation, and BI RBAC tests."""

from __future__ import annotations

from rapidopulse.db.config import connect_as, load_db_settings
from rapidopulse.eda.extracts import verify_phase0_raw_integrity
from rapidopulse.warehouse.build import load_star_schema
from rapidopulse.warehouse.validate import (
    ANALYTICS_TABLES,
    ANALYTICS_VIEWS,
    run_phase3_validations,
    verify_phase3_bi_rbac,
)


def test_star_schema_dimensions_and_fact_uniqueness_and_no_fabrication() -> None:
    cfg = load_db_settings()
    with connect_as("bi_ro", cfg) as conn, conn.cursor() as cur:
        expected_counts = {
            "dim_date": 61,
            "dim_time": 1440,
            "dim_service": 5,
            "dim_ride_status": 2,
            "dim_payment_method": 5,
            "dim_location": 13364,
            "fact_rides": 50000,
        }
        for tbl, exp in expected_counts.items():
            cur.execute(f"SELECT COUNT(*) FROM analytics.{tbl}")
            assert cur.fetchone()[0] == exp, f"Unexpected row count for analytics.{tbl}"

        # Confirm zero fabricated payment channels (Cash/Card absent)
        cur.execute("SELECT payment_method_clean FROM analytics.dim_payment_method ORDER BY payment_method_clean")
        pms = [r[0] for r in cur.fetchall()]
        assert pms == ["Amazon Pay", "GPay", "Not Applicable (Cancelled)", "Paytm", "QR scan"]

        # Confirm zero fabricated services
        cur.execute("SELECT original_service_name FROM analytics.dim_service ORDER BY original_service_name")
        svcs = [r[0] for r in cur.fetchall()]
        assert svcs == ["auto", "bike", "bike lite", "cab economy", "parcel"]

        # Confirm zero fabricated GPS columns in dim_location
        cur.execute(
            """
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = 'analytics' AND table_name = 'dim_location'
            """
        )
        loc_cols = {r[0].lower() for r in cur.fetchall()}
        assert not any(k in col for col in loc_cols for k in ("lat", "lon", "lng", "geom", "poly"))


def test_star_schema_integrity_and_exact_paise_reconciliation() -> None:
    cfg = load_db_settings()
    with connect_as("admin", cfg) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT run_id::TEXT FROM audit.etl_runs WHERE stage = 'analytics_star_load' AND status = 'SUCCESS' ORDER BY started_at DESC LIMIT 1"
        )
        latest_run_id = cur.fetchone()[0]

    res = run_phase3_validations(latest_run_id, cfg)
    assert len(res["integrity_checks"]) == 10
    assert res["integrity_failures"] == [], f"Star schema integrity failures: {res['integrity_failures']}"
    assert len(res["financial_reconciliation"]) == 10
    assert res["financial_failures"] == [], f"Star schema financial failures: {res['financial_failures']}"

    # Verify exact expected view row counts via rapidopulse_bi_ro
    snaps = res["bi_ro_view_snapshots"]
    assert set(snaps.keys()) == set(ANALYTICS_VIEWS)
    assert snaps["vw_executive_ride_summary"]["row_count"] == 1
    assert snaps["vw_completed_vs_cancelled_metrics"]["row_count"] == 2
    assert snaps["vw_service_line_performance"]["row_count"] == 2
    assert snaps["vw_service_category_performance"]["row_count"] == 5
    assert snaps["vw_gross_completed_booking_value"]["row_count"] == 6  # 3 months x 2 service lines
    assert snaps["vw_payment_method_breakdown"]["row_count"] == 5
    assert snaps["vw_pickup_drop_locality_analysis"]["row_count"] == 152
    assert snaps["vw_daily_ride_distribution"]["row_count"] == 61
    assert snaps["vw_hourly_ride_distribution"]["row_count"] == 24
    assert snaps["vw_data_quality_monitoring"]["row_count"] == 12


def test_no_forbidden_financial_terminology_in_analytics_views() -> None:
    cfg = load_db_settings()
    forbidden = ("net_revenue", "profit", "commission", "take_rate", "margin")
    with connect_as("bi_ro", cfg) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT table_name, column_name
            FROM information_schema.columns
            WHERE table_schema = 'analytics'
            """
        )
        for tbl, col in cur.fetchall():
            for bad in forbidden:
                assert bad not in col.lower(), f"Forbidden financial term '{bad}' found in analytics.{tbl}.{col}"


def test_bi_ro_role_rbac_across_all_analytics_tables_and_views() -> None:
    checks = verify_phase3_bi_rbac()
    # 7 tables + 10 views + 4 denied writes + 3 denied schema reads = 24 checks
    assert len(checks) == len(ANALYTICS_TABLES) + len(ANALYTICS_VIEWS) + 7
    failed = [c for c in checks if c["status"] != "PASS"]
    assert failed == [], f"BI_RO RBAC failures: {failed}"


def test_star_schema_loader_is_idempotent_and_raw_remains_immutable() -> None:
    cfg = load_db_settings()
    res = load_star_schema(cfg)
    assert res["status"] == "SUCCESS"
    assert res["rows_read"] == 50000
    assert res["rows_inserted"] == 0
    assert res["rows_updated"] == 0
    assert verify_phase0_raw_integrity()["is_intact"] is True
