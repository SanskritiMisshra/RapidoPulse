"""Reproducible Phase 2 orchestrator: provision PostgreSQL, run idempotent ETL, validate, and benchmark."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from rapidopulse.config import dump_deterministic_json
from rapidopulse.db.benchmark import run_index_benchmark
from rapidopulse.db.config import ARTIFACTS_PHASE2_DIR, PRIMARY_CSV_PATH, load_db_settings
from rapidopulse.db.etl import ingest_raw_csv, transform_raw_to_staging
from rapidopulse.db.provision import provision_database
from rapidopulse.db.validate import run_sql_validations_and_reconciliation, verify_rbac_permissions
from rapidopulse.eda.extracts import verify_phase0_raw_integrity


def _write_csv(rows: list[dict[str, Any]], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(path, index=False, lineterminator="\n")
    return path


def run_phase2_pipeline(benchmark_iterations: int = 5) -> dict[str, Any]:
    """Execute end-to-end Phase 2 PostgreSQL engineering, verification, and benchmarking."""
    cfg = load_db_settings()
    raw_integrity_before = verify_phase0_raw_integrity()

    # 1. Provision database, roles, 4 schemas, and tables (indexes benchmarked cleanly below)
    provision_info = provision_database(cfg, apply_indexes=False)

    # 2. Initial ETL run (raw CSV -> raw.rides_source -> staging.rides_cleaned)
    raw_run_1 = ingest_raw_csv(PRIMARY_CSV_PATH, cfg, verify_manifest=True)
    stg_run_1 = transform_raw_to_staging(cfg, source_sha256=raw_run_1["source_file_sha256"])

    # 3. Restartability / idempotency verification (re-running both stages must insert/update 0 rows)
    raw_run_2 = ingest_raw_csv(PRIMARY_CSV_PATH, cfg, verify_manifest=True)
    stg_run_2 = transform_raw_to_staging(cfg, source_sha256=raw_run_2["source_file_sha256"])

    # 4. Pre-index vs post-index query benchmarking (leaves justified indexes installed!)
    benchmark_results = run_index_benchmark(cfg, iterations=benchmark_iterations)

    # 5. Independent SQL validation & exact-paise financial reconciliation
    validation_results = run_sql_validations_and_reconciliation(stg_run_1["run_id"], cfg)

    # 6. Empirical RBAC least-privilege testing across bi_ro and etl roles
    rbac_checks = verify_rbac_permissions(cfg)

    # 7. Final raw CSV immutability check
    raw_integrity_after = verify_phase0_raw_integrity()

    payload = {
        "provision": provision_info,
        "etl_initial_run": {"raw_ingestion": raw_run_1, "staging_transform": stg_run_1},
        "etl_restartability_run": {"raw_ingestion": raw_run_2, "staging_transform": stg_run_2},
        "validations": validation_results,
        "rbac_checks": rbac_checks,
        "benchmarks": benchmark_results,
        "raw_integrity_before": raw_integrity_before,
        "raw_integrity_after": raw_integrity_after,
    }

    ARTIFACTS_PHASE2_DIR.mkdir(parents=True, exist_ok=True)
    dump_deterministic_json(payload, ARTIFACTS_PHASE2_DIR / "phase2_postgres_audit.json")
    _write_csv(validation_results["validation_checks"], ARTIFACTS_PHASE2_DIR / "sql_validation_checks.csv")
    _write_csv(validation_results["financial_reconciliation"], ARTIFACTS_PHASE2_DIR / "sql_financial_reconciliation.csv")
    _write_csv(rbac_checks, ARTIFACTS_PHASE2_DIR / "rbac_permission_checks.csv")
    _write_csv(benchmark_results["comparison"], ARTIFACTS_PHASE2_DIR / "query_index_benchmarks.csv")
    _write_csv(benchmark_results["table_sizes"], ARTIFACTS_PHASE2_DIR / "table_storage_sizes.csv")
    _write_csv(benchmark_results["index_sizes"], ARTIFACTS_PHASE2_DIR / "index_storage_sizes.csv")

    return payload


def main() -> int:
    res = run_phase2_pipeline(benchmark_iterations=5)
    r1 = res["etl_initial_run"]["raw_ingestion"]
    s1 = res["etl_initial_run"]["staging_transform"]
    r2 = res["etl_restartability_run"]["raw_ingestion"]
    s2 = res["etl_restartability_run"]["staging_transform"]
    val = res["validations"]
    rbac_fails = [c for c in res["rbac_checks"] if c["status"] != "PASS"]

    print(f"PostgreSQL provisioned: {res['provision']['pg_version']}")
    print(f"Initial Raw COPY:     read={r1['rows_read']:,}, inserted={r1['rows_inserted']:,}, rejected={r1['rows_rejected']}, time={r1['duration_ms']:.1f} ms")
    print(f"Initial Staging SQL:  read={s1['rows_read']:,}, inserted={s1['rows_inserted']:,}, updated={s1['rows_updated']}, time={s1['duration_ms']:.1f} ms")
    print(f"Restart Raw Idemp:    inserted={r2['rows_inserted']}, updated={r2['rows_updated']} (time={r2['duration_ms']:.1f} ms)")
    print(f"Restart Stg Idemp:    inserted={s2['rows_inserted']}, updated={s2['rows_updated']} (time={s2['duration_ms']:.1f} ms)")
    print(f"SQL Validations:      {len(val['validation_checks'])} run, {len(val['validation_failures'])} FAIL, {len(val['validation_warnings'])} WARNING")
    print(f"Financial Controls:   {len(val['financial_reconciliation'])} run, {len(val['financial_failures'])} FAIL")
    print(f"RBAC Checks:          {len(res['rbac_checks'])} run, {len(rbac_fails)} FAIL")
    print(f"Raw Integrity Intact: {res['raw_integrity_after']['is_intact']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
