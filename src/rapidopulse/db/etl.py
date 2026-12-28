"""Idempotent, auditable raw CSV ingestion and SQL staging transformation pipeline."""

from __future__ import annotations

import csv
import json
import re
import time
import uuid
from pathlib import Path
from typing import Any

from rapidopulse.db.config import (
    ETL_SQL_DIR,
    PRIMARY_CSV_PATH,
    RAW_MANIFEST_PATH,
    DatabaseSettings,
    connect_as,
    load_db_settings,
)
from rapidopulse.eda.extracts import verify_phase0_raw_integrity
from rapidopulse.profiling.file_audit import compute_sha256

EXPECTED_CSV_HEADERS = [
    "services",
    "date",
    "time",
    "ride_status",
    "source",
    "destination",
    "duration",
    "ride_id",
    "distance",
    "ride_charge",
    "misc_charge",
    "total_fare",
    "payment_method",
]
_RIDE_ID_RE = re.compile(r"^RD[0-9]{16}$")


def _validate_raw_row(row: list[str]) -> str | None:
    """Return rejection reason if a raw CSV line is structurally malformed; None if valid."""
    if len(row) != len(EXPECTED_CSV_HEADERS):
        return f"Expected {len(EXPECTED_CSV_HEADERS)} columns, found {len(row)}"
    ride_id = row[7].strip()
    if not _RIDE_ID_RE.match(ride_id):
        return f"Invalid ride_id format: '{ride_id}'"
    if not row[1].strip() or not row[2].strip():
        return "Missing date or time value"
    return None


def ingest_raw_csv(
    csv_path: Path = PRIMARY_CSV_PATH,
    settings: DatabaseSettings | None = None,
    verify_manifest: bool = True,
) -> dict[str, Any]:
    """Ingest rides_data.csv into raw.rides_source as rapidopulse_etl (idempotent & auditable).

    - Uses COPY into a session temp table followed by ON CONFLICT (ride_id) DO NOTHING.
    - Never silently discards malformed rows (quarantines them into audit.raw_rejected_records).
    - Logs start/end timestamps, checksum, row counts, and status into audit.etl_runs.
    """
    cfg = settings or load_db_settings()
    if verify_manifest:
        verify_phase0_raw_integrity(manifest_path=RAW_MANIFEST_PATH)

    source_sha256 = compute_sha256(csv_path)
    run_id = str(uuid.uuid4())
    t0 = time.perf_counter()

    # Open dedicated audit-start commit so even a crash leaves an identifiable RUNNING/FAILED run
    with connect_as("etl", cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO audit.etl_runs (
                    run_id, pipeline_name, stage, started_at,
                    source_file_name, source_file_sha256, status
                ) VALUES (%s, %s, %s, NOW(), %s, %s, 'RUNNING')
                """,
                (run_id, "rapidopulse_phase2_etl", "raw_ingestion", csv_path.name, source_sha256),
            )
        conn.commit()

        rows_read = 0
        rows_inserted = 0
        rows_updated = 0
        rejected: list[tuple[int, str, str]] = []

        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TEMP TABLE tmp_rides_raw_load (
                        ride_id TEXT,
                        services TEXT,
                        date TEXT,
                        time TEXT,
                        ride_status TEXT,
                        source TEXT,
                        destination TEXT,
                        duration TEXT,
                        distance TEXT,
                        ride_charge TEXT,
                        misc_charge TEXT,
                        total_fare TEXT,
                        payment_method TEXT,
                        source_row_number INTEGER
                    ) ON COMMIT DROP
                    """
                )

                with csv_path.open("r", encoding="utf-8", newline="") as f:
                    reader = csv.reader(f)
                    header = next(reader, None)
                    if header != EXPECTED_CSV_HEADERS:
                        raise ValueError(
                            f"CSV header mismatch: expected {EXPECTED_CSV_HEADERS}, got {header}"
                        )

                    with cur.copy(
                        "COPY tmp_rides_raw_load (ride_id, services, date, time, ride_status, "
                        "source, destination, duration, distance, ride_charge, misc_charge, "
                        "total_fare, payment_method, source_row_number) FROM STDIN"
                    ) as copy:
                        for line_num, row in enumerate(reader, start=1):
                            rows_read += 1
                            reason = _validate_raw_row(row)
                            if reason is not None:
                                rejected.append((line_num, ",".join(row), reason))
                                continue
                            # Reorder so ride_id is first
                            copy.write_row(
                                (
                                    row[7],  # ride_id
                                    row[0],  # services
                                    row[1],  # date
                                    row[2],  # time
                                    row[3],  # ride_status
                                    row[4],  # source
                                    row[5],  # destination
                                    row[6],  # duration
                                    row[8],  # distance
                                    row[9],  # ride_charge
                                    row[10], # misc_charge
                                    row[11], # total_fare
                                    row[12], # payment_method
                                    line_num,
                                )
                            )

                if rejected:
                    cur.executemany(
                        """
                        INSERT INTO audit.raw_rejected_records (
                            run_id, source_file_name, source_line_number, raw_payload, rejection_reason
                        ) VALUES (%s, %s, %s, %s, %s)
                        """,
                        [(run_id, csv_path.name, ln, payload, reason) for ln, payload, reason in rejected],
                    )

                cur.execute(
                    """
                    WITH ins AS (
                        INSERT INTO raw.rides_source (
                            ride_id, services, date, time, ride_status,
                            source, destination, duration, distance,
                            ride_charge, misc_charge, total_fare, payment_method,
                            source_row_number, source_file_name, source_file_sha256,
                            ingested_at, etl_run_id
                        )
                        SELECT
                            ride_id, services, date, time, ride_status,
                            source, destination, duration, distance,
                            ride_charge, misc_charge, total_fare, payment_method,
                            source_row_number, %s, %s, NOW(), %s::UUID
                        FROM tmp_rides_raw_load
                        ON CONFLICT (ride_id) DO NOTHING
                        RETURNING ride_id
                    )
                    SELECT COUNT(*) FROM ins
                    """,
                    (csv_path.name, source_sha256, run_id),
                )
                rows_inserted = int(cur.fetchone()[0])

                duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                cur.execute(
                    """
                    UPDATE audit.etl_runs
                    SET ended_at = NOW(),
                        duration_ms = %s,
                        rows_read = %s,
                        rows_inserted = %s,
                        rows_updated = %s,
                        rows_rejected = %s,
                        status = 'SUCCESS',
                        metadata_json = %s::JSONB
                    WHERE run_id = %s::UUID
                    """,
                    (
                        duration_ms,
                        rows_read,
                        rows_inserted,
                        rows_updated,
                        len(rejected),
                        json.dumps({"idempotent_skipped": rows_read - len(rejected) - rows_inserted}),
                        run_id,
                    ),
                )
            conn.commit()
            return {
                "run_id": run_id,
                "stage": "raw_ingestion",
                "status": "SUCCESS",
                "source_file_name": csv_path.name,
                "source_file_sha256": source_sha256,
                "rows_read": rows_read,
                "rows_inserted": rows_inserted,
                "rows_updated": rows_updated,
                "rows_rejected": len(rejected),
                "duration_ms": duration_ms,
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
                        rows_read = %s,
                        rows_rejected = %s,
                        status = 'FAILED',
                        error_detail = %s
                    WHERE run_id = %s::UUID
                    """,
                    (duration_ms, rows_read, len(rejected), f"{type(exc).__name__}: {exc}", run_id),
                )
            conn.commit()
            raise


def transform_raw_to_staging(
    settings: DatabaseSettings | None = None,
    source_file_name: str = PRIMARY_CSV_PATH.name,
    source_sha256: str | None = None,
) -> dict[str, Any]:
    """Run set-based SQL transformation from raw.rides_source to staging.rides_cleaned as rapidopulse_etl."""
    cfg = settings or load_db_settings()
    sha = source_sha256 or compute_sha256(PRIMARY_CSV_PATH)
    run_id = str(uuid.uuid4())
    transform_sql = (ETL_SQL_DIR / "transform_raw_to_staging.sql").read_text(encoding="utf-8")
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
                (run_id, "rapidopulse_phase2_etl", "staging_transform", source_file_name, sha),
            )
        conn.commit()

        try:
            with conn.cursor() as cur:
                cur.execute(transform_sql, {"etl_run_id": run_id})
                rows_read, rows_inserted, rows_updated = [int(x) for x in cur.fetchone()]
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
                        json.dumps({"unchanged_idempotent_rows": rows_read - rows_inserted - rows_updated}),
                        run_id,
                    ),
                )
            conn.commit()
            return {
                "run_id": run_id,
                "stage": "staging_transform",
                "status": "SUCCESS",
                "source_file_sha256": sha,
                "rows_read": rows_read,
                "rows_inserted": rows_inserted,
                "rows_updated": rows_updated,
                "rows_rejected": 0,
                "duration_ms": duration_ms,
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
