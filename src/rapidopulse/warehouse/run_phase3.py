"""Reproducible Phase 3 orchestrator: build analytics star schema, load, validate, test BI RBAC, and benchmark."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pandas as pd

from rapidopulse.config import PROJECT_ROOT, dump_deterministic_json
from rapidopulse.db.config import load_db_settings
from rapidopulse.db.provision import ensure_postgres_running
from rapidopulse.eda.extracts import verify_phase0_raw_integrity
from rapidopulse.warehouse.benchmark import run_analytics_index_benchmark
from rapidopulse.warehouse.build import load_star_schema, provision_analytics_star_schema
from rapidopulse.warehouse.validate import run_phase3_validations, verify_phase3_bi_rbac

REPORTS_PHASE3_DIR = PROJECT_ROOT / "reports" / "phase_3"
ARTIFACTS_PHASE3_DIR = REPORTS_PHASE3_DIR / "artifacts"


def _write_csv(rows: list[dict[str, Any]], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(path, index=False, lineterminator="\n")
    return path


def run_phase3_pipeline(benchmark_iterations: int = 5, stop_cluster_if_started: bool = True) -> dict[str, Any]:
    """Execute end-to-end Phase 3 star schema build, idempotent reload, validation, RBAC, and benchmarking."""
    cfg = load_db_settings()
    raw_before = verify_phase0_raw_integrity()
    cluster = ensure_postgres_running(cfg)

    try:
        # 1. Provision star schema tables & analytical views (indexes benchmarked below)
        prov = provision_analytics_star_schema(cfg, apply_indexes=False)

        # 2. Initial load + idempotent restartability run
        load_run_1 = load_star_schema(cfg)
        load_run_2 = load_star_schema(cfg)

        # 3. Pre- vs post-index BI query benchmark (leaves justified indexes installed)
        benchmarks = run_analytics_index_benchmark(cfg, iterations=benchmark_iterations)

        # 4. Star-schema integrity & exact-paise financial reconciliation across all tables & views
        validations = run_phase3_validations(load_run_1["run_id"], cfg)

        # 5. Live rapidopulse_bi_ro RBAC verification across all 17 analytics objects + denied schemas
        rbac_checks = verify_phase3_bi_rbac(cfg)

        raw_after = verify_phase0_raw_integrity()

        payload = {
            "provision": prov,
            "initial_load": load_run_1,
            "restartability_load": load_run_2,
            "validations": validations,
            "bi_rbac_checks": rbac_checks,
            "benchmarks": benchmarks,
            "raw_integrity_before": raw_before,
            "raw_integrity_after": raw_after,
        }

        ARTIFACTS_PHASE3_DIR.mkdir(parents=True, exist_ok=True)
        dump_deterministic_json(payload, ARTIFACTS_PHASE3_DIR / "phase3_warehouse_audit.json")
        _write_csv(validations["integrity_checks"], ARTIFACTS_PHASE3_DIR / "star_schema_integrity_checks.csv")
        _write_csv(validations["financial_reconciliation"], ARTIFACTS_PHASE3_DIR / "star_schema_financial_reconciliation.csv")
        _write_csv(rbac_checks, ARTIFACTS_PHASE3_DIR / "bi_ro_rbac_checks.csv")
        _write_csv(benchmarks["comparison"], ARTIFACTS_PHASE3_DIR / "analytics_query_benchmarks.csv")
        _write_csv(benchmarks["table_sizes"], ARTIFACTS_PHASE3_DIR / "analytics_table_sizes.csv")
        _write_csv(benchmarks["index_sizes"], ARTIFACTS_PHASE3_DIR / "analytics_index_sizes.csv")

        return payload
    finally:
        if stop_cluster_if_started and cluster["cluster_status"] != "already_running":
            subprocess.run(
                [str(cfg.pg_bin_dir / "pg_ctl.exe"), "-D", str(cfg.pg_data_dir), "-m", "fast", "stop"],
                check=False,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )


def main() -> int:
    res = run_phase3_pipeline(benchmark_iterations=5, stop_cluster_if_started=True)
    l1 = res["initial_load"]
    l2 = res["restartability_load"]
    v = res["validations"]
    rbac_fails = [c for c in res["bi_rbac_checks"] if c["status"] != "PASS"]

    print(f"Star Schema Load #1:   read={l1['rows_read']:,}, inserted={l1['rows_inserted']:,}, updated={l1['rows_updated']}, dims={l1['dim_load_ms']}ms, fact={l1['fact_load_ms']}ms")
    print(f"Star Schema Restart:   inserted={l2['rows_inserted']}, updated={l2['rows_updated']}, total={l2['duration_ms']}ms")
    print(f"Dimension Counts:      {l1['dimension_counts']}")
    print(f"Integrity Checks:      {len(v['integrity_checks'])} run, {len(v['integrity_failures'])} FAIL")
    print(f"Financial Controls:    {len(v['financial_reconciliation'])} run, {len(v['financial_failures'])} FAIL")
    print(f"BI_RO RBAC Checks:     {len(res['bi_rbac_checks'])} run, {len(rbac_fails)} FAIL")
    print(f"Raw Integrity Intact:  {res['raw_integrity_after']['is_intact']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
