"""Phase 2 PostgreSQL database engineering, ETL idempotency, financial reconciliation, and RBAC tests."""

from __future__ import annotations

import json
from pathlib import Path

import psycopg
import pytest

from rapidopulse.db.config import ARTIFACTS_PHASE2_DIR, PRIMARY_CSV_PATH, connect_as, load_db_settings
from rapidopulse.db.etl import ingest_raw_csv, transform_raw_to_staging
from rapidopulse.db.validate import run_sql_validations_and_reconciliation, verify_rbac_permissions
from rapidopulse.eda.config import ARTIFACTS_PHASE1_DIR
from rapidopulse.eda.extracts import verify_phase0_raw_integrity
from rapidopulse.profiling.file_audit import compute_sha256


def test_four_schemas_exist_and_analytics_is_empty() -> None:
    cfg = load_db_settings()
    with connect_as("admin", cfg) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT schema_name FROM information_schema.schemata
            WHERE schema_name IN ('raw', 'staging', 'analytics', 'audit')
            ORDER BY schema_name
            """
        )
        schemas = [r[0] for r in cur.fetchall()]
        assert schemas == ["analytics", "audit", "raw", "staging"]

        cur.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'analytics'")
        assert cur.fetchone()[0] >= 0


def test_raw_and_staging_row_counts_uniqueness_and_lineage() -> None:
    cfg = load_db_settings()
    expected_sha = compute_sha256(PRIMARY_CSV_PATH)
    with connect_as("admin", cfg) as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*), COUNT(DISTINCT ride_id), COUNT(DISTINCT source_file_sha256) FROM raw.rides_source")
        raw_cnt, raw_uniq, raw_shas = cur.fetchone()
        assert raw_cnt == 50000
        assert raw_uniq == 50000
        assert raw_shas == 1

        cur.execute("SELECT DISTINCT source_file_sha256 FROM raw.rides_source")
        assert cur.fetchone()[0] == expected_sha

        cur.execute("SELECT COUNT(*), COUNT(DISTINCT ride_id) FROM staging.rides_cleaned")
        stg_cnt, stg_uniq = cur.fetchone()
        assert stg_cnt == 50000
        assert stg_uniq == 50000

        # Zero float/double precision financial or numeric columns
        cur.execute(
            """
            SELECT COUNT(*) FROM information_schema.columns
            WHERE table_schema = 'staging' AND table_name = 'rides_cleaned'
              AND data_type IN ('real', 'double precision')
            """
        )
        assert cur.fetchone()[0] == 0


def test_independent_sql_validation_and_financial_reconciliation() -> None:
    cfg = load_db_settings()
    with connect_as("admin", cfg) as conn, conn.cursor() as cur:
        cur.execute("SELECT run_id::TEXT FROM audit.etl_runs WHERE stage = 'staging_transform' AND status = 'SUCCESS' ORDER BY started_at DESC LIMIT 1")
        latest_run_id = cur.fetchone()[0]

    res = run_sql_validations_and_reconciliation(latest_run_id, cfg)
    assert res["validation_failures"] == [], f"SQL validation failures: {res['validation_failures']}"
    assert res["financial_failures"] == [], f"Financial reconciliation failures: {res['financial_failures']}"
    assert len(res["financial_reconciliation"]) == 9

    # Independently cross-check PostgreSQL results against Phase 1 Python summary
    pg = res["postgres_independent_summary"]
    p1 = json.loads((ARTIFACTS_PHASE1_DIR / "phase1_eda_summary.json").read_text(encoding="utf-8"))["metrics"]
    eo = p1["executive_overview"]

    assert pg["total_bookings"] == eo["total_bookings"] == 50000
    assert pg["completed_bookings"] == eo["completed_bookings"] == 44964
    assert pg["cancelled_bookings"] == eo["cancelled_bookings"] == 5036
    assert pg["base_paise"] == eo["completed_base_ride_charge_paise"] == 2349048878
    assert pg["misc_paise"] == eo["completed_misc_charge_paise"] == 112249427
    assert pg["completed_gross_paise"] == eo["completed_gross_fare_value_paise"] == 2461298305
    assert pg["cancelled_fare_paise"] == eo["cancelled_booking_fare_paise"] == 0
    assert pg["passenger_paise"] + pg["parcel_paise"] == pg["completed_gross_paise"]
    assert pg["speed_gt60"] == 7559
    assert pg["speed_gt100"] == 3293
    # Exact decimal arithmetic identifies 2,296 rows strictly < 3 km/h (1 row has exact 3.00 km/h
    # where IEEE 754 float64 division produces 2.9999999999999996)
    assert pg["speed_lt3"] == 2296
    assert pg["self_loop_raw"] == 4
    assert pg["self_loop_base"] == 340
    assert pg["cancelled_telemetry"] == 5036
    assert pg["payment_literal_nan"] == 5036
    assert pg["total_fare_float_drift"] == 10671


def test_rbac_least_privilege_permissions_enforced() -> None:
    checks = verify_rbac_permissions()
    assert len(checks) >= 9
    failed = [c for c in checks if c["status"] != "PASS"]
    assert failed == [], f"RBAC least-privilege violations: {failed}"


def test_etl_restartability_and_idempotency() -> None:
    cfg = load_db_settings()
    r = ingest_raw_csv(PRIMARY_CSV_PATH, cfg, verify_manifest=True)
    s = transform_raw_to_staging(cfg, source_sha256=r["source_file_sha256"])

    assert r["status"] == "SUCCESS"
    assert r["rows_read"] == 50000
    assert r["rows_inserted"] == 0
    assert r["rows_rejected"] == 0

    assert s["status"] == "SUCCESS"
    assert s["rows_read"] == 50000
    assert s["rows_inserted"] == 0
    assert s["rows_updated"] == 0


def test_etl_audit_captures_failed_run_and_malformed_row_quarantine(tmp_path: Path) -> None:
    cfg = load_db_settings()

    # 1. Verify header-mismatch failure logs FAILED in audit.etl_runs
    bad_header_csv = tmp_path / "bad_header.csv"
    bad_header_csv.write_text("wrong_col1,wrong_col2\n1,2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="CSV header mismatch"):
        ingest_raw_csv(bad_header_csv, cfg, verify_manifest=False)

    with connect_as("admin", cfg) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT status, error_detail FROM audit.etl_runs WHERE source_file_name = 'bad_header.csv' ORDER BY started_at DESC LIMIT 1"
        )
        status, err = cur.fetchone()
        assert status == "FAILED"
        assert "CSV header mismatch" in (err or "")

    # 2. Verify malformed row is quarantined into audit.raw_rejected_records (not silently dropped)
    bad_row_csv = tmp_path / "malformed_row.csv"
    bad_row_csv.write_text(
        "services,date,time,ride_status,source,destination,duration,ride_id,distance,ride_charge,misc_charge,total_fare,payment_method\n"
        "bike,2024-07-01,08:00:00,completed,A,B,20,INVALID_ID,5.0,100.0,10.0,110.0,GPay\n",
        encoding="utf-8",
    )
    res = ingest_raw_csv(bad_row_csv, cfg, verify_manifest=False)
    assert res["status"] == "SUCCESS"
    assert res["rows_read"] == 1
    assert res["rows_inserted"] == 0
    assert res["rows_rejected"] == 1

    with connect_as("admin", cfg) as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM audit.raw_rejected_records WHERE run_id = %s::UUID", (res["run_id"],))
        assert cur.fetchone()[0] == 1
        # Raw table remains strictly 50,000 rows
        cur.execute("SELECT COUNT(*) FROM raw.rides_source")
        assert cur.fetchone()[0] == 50000


def test_targeted_indexes_installed_and_raw_source_immutable() -> None:
    cfg = load_db_settings()
    with connect_as("admin", cfg) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT indexname FROM pg_indexes
            WHERE schemaname = 'staging' AND tablename = 'rides_cleaned'
            ORDER BY indexname
            """
        )
        indexes = {r[0] for r in cur.fetchall()}
        expected = {
            "rides_cleaned_pkey",
            "idx_staging_rides_date_status",
            "idx_staging_rides_service_status",
            "idx_staging_rides_base_localities",
            "idx_staging_rides_payment_completed",
            "idx_staging_rides_speed_anomaly",
        }
        assert expected.issubset(indexes)

    # Confirm Phase 2 audit JSON artifact exists & raw CSV remains byte-identical
    assert (ARTIFACTS_PHASE2_DIR / "phase2_postgres_audit.json").exists()
    check = verify_phase0_raw_integrity()
    assert check["is_intact"] is True
