"""Phase 3 DDL provisioning and idempotent star-schema ETL loader (staging -> analytics)."""

from __future__ import annotations

import json
import time
import uuid
from typing import Any

from rapidopulse.db.config import (
    DDL_DIR,
    DATABASE_DIR,
    ETL_SQL_DIR,
    PRIMARY_CSV_PATH,
    DatabaseSettings,
    connect_as,
    load_db_settings,
)
from rapidopulse.db.provision import ensure_postgres_running
from rapidopulse.profiling.file_audit import compute_sha256

PHASE3_DDL_DIR = DDL_DIR / "phase_3"
PHASE3_ETL_DIR = ETL_SQL_DIR / "phase_3"
VIEWS_DIR = DATABASE_DIR / "views"


def provision_analytics_star_schema(
    settings: DatabaseSettings | None = None,
    apply_indexes: bool = True,
) -> dict[str, Any]:
    """Create Phase 3 dimension tables, fact_rides, analytical views, and optional indexes as rapidopulse_admin."""
    cfg = settings or load_db_settings()
    ensure_postgres_running(cfg)

    ddl_executed: list[str] = []
    with connect_as("admin", cfg, autocommit=False) as conn:
        with conn.cursor() as cur:
            for fname in ("01_create_dimensions.sql", "02_create_fact_rides.sql"):
                cur.execute((PHASE3_DDL_DIR / fname).read_text(encoding="utf-8"))
                ddl_executed.append(f"ddl/phase_3/{fname}")
            if apply_indexes:
                cur.execute((PHASE3_DDL_DIR / "03_create_analytics_indexes.sql").read_text(encoding="utf-8"))
                ddl_executed.append("ddl/phase_3/03_create_analytics_indexes.sql")
            cur.execute((VIEWS_DIR / "01_create_analytical_views.sql").read_text(encoding="utf-8"))
            ddl_executed.append("views/01_create_analytical_views.sql")
        conn.commit()

    # Reinforce least-privilege grants explicitly without weakening any existing restrictions
    with connect_as("superuser", cfg, autocommit=False) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA analytics TO rapidopulse_etl;
                REVOKE DELETE, TRUNCATE ON ALL TABLES IN SCHEMA analytics FROM rapidopulse_etl;
                GRANT USAGE ON SCHEMA analytics TO rapidopulse_bi_ro;
                GRANT SELECT ON ALL TABLES IN SCHEMA analytics TO rapidopulse_bi_ro;
                REVOKE INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER ON ALL TABLES IN SCHEMA analytics FROM rapidopulse_bi_ro;
                """
            )
        conn.commit()

    return {"ddl_executed": ddl_executed}


def load_star_schema(
    settings: DatabaseSettings | None = None,
    source_file_name: str = PRIMARY_CSV_PATH.name,
    source_sha256: str | None = None,
) -> dict[str, Any]:
    """Idempotently load all 6 analytics dimensions and analytics.fact_rides as rapidopulse_etl."""
    cfg = settings or load_db_settings()
    sha = source_sha256 or compute_sha256(PRIMARY_CSV_PATH)
    run_id = str(uuid.uuid4())
    dim_sql = (PHASE3_ETL_DIR / "01_load_dimensions.sql").read_text(encoding="utf-8")
    fact_sql = (PHASE3_ETL_DIR / "02_load_fact_rides.sql").read_text(encoding="utf-8")
    t0 = time.perf_counter()

    with connect_as("etl", cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO audit.etl_runs (
                    run_id, pipeline_name, stage, started_at,
                    source_file_name, source_file_sha256, status
                ) VALUES (%s, %s, %s, NOW(), %s, %s, 'RUNNING')
                """,
                (run_id, "rapidopulse_phase3_warehouse", "analytics_star_load", source_file_name, sha),
            )
        conn.commit()

        try:
            with conn.cursor() as cur:
                t_dim0 = time.perf_counter()
                cur.execute(dim_sql)
                dim_ms = round((time.perf_counter() - t_dim0) * 1000.0, 2)

                t_fact0 = time.perf_counter()
                cur.execute(fact_sql, {"etl_run_id": run_id})
                rows_read, rows_inserted, rows_updated = [int(x) for x in cur.fetchone()]
                fact_ms = round((time.perf_counter() - t_fact0) * 1000.0, 2)

                # Capture dimension row counts
                dim_counts = {}
                for tbl in ("dim_date", "dim_time", "dim_service", "dim_ride_status", "dim_payment_method", "dim_location"):
                    cur.execute(f"SELECT COUNT(*) FROM analytics.{tbl}")
                    dim_counts[tbl] = int(cur.fetchone()[0])

                duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                cur.execute(
                    """
                    UPDATE audit.etl_runs
                    SET ended_at = NOW(),
                        duration_ms = %s,
                        rows_read = %s,
                        rows_inserted = %s,
                        rows_updated = %s,
                        rows_rejected = 0,
                        status = 'SUCCESS',
                        metadata_json = %s::JSONB
                    WHERE run_id = %s::UUID
                    """,
                    (
                        duration_ms,
                        rows_read,
                        rows_inserted,
                        rows_updated,
                        json.dumps({"dim_load_ms": dim_ms, "fact_load_ms": fact_ms, "dimension_counts": dim_counts}),
                        run_id,
                    ),
                )
            conn.commit()
            return {
                "run_id": run_id,
                "stage": "analytics_star_load",
                "status": "SUCCESS",
                "rows_read": rows_read,
                "rows_inserted": rows_inserted,
                "rows_updated": rows_updated,
                "rows_rejected": 0,
                "dim_load_ms": dim_ms,
                "fact_load_ms": fact_ms,
                "duration_ms": duration_ms,
                "dimension_counts": dim_counts,
            }
        except Exception as exc:
            conn.rollback()
            duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE audit.etl_runs
                    SET ended_at = NOW(),
                        duration_ms = %s,
                        status = 'FAILED',
                        error_detail = %s
                    WHERE run_id = %s::UUID
                    """,
                    (duration_ms, f"{type(exc).__name__}: {exc}", run_id),
                )
            conn.commit()
            raise
