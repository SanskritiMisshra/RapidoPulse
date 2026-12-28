"""Reproducible Phase 4 CLI orchestrator: build PBIR, validate PBIP/TMDL/PBIR, reconcile DAX vs PostgreSQL, render screenshots."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pandas as pd

from rapidopulse.config import PROJECT_ROOT, dump_deterministic_json
from rapidopulse.db.config import load_db_settings
from rapidopulse.db.provision import ensure_postgres_running
from rapidopulse.eda.extracts import verify_phase0_raw_integrity
from rapidopulse.powerbi.pbir_builder import REPORT_DIR, build_pbir_report
from rapidopulse.powerbi.render_screenshots import render_all_six_page_screenshots
from rapidopulse.powerbi.validate_powerbi import reconcile_dax_against_postgres, validate_pbip_project

REPORTS_PHASE4_DIR = PROJECT_ROOT / "reports" / "phase_4"
ARTIFACTS_PHASE4_DIR = REPORTS_PHASE4_DIR / "artifacts"
SCREENSHOTS_PHASE4_DIR = REPORTS_PHASE4_DIR / "screenshots"


def _write_csv(rows: list[dict[str, Any]], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(path, index=False, lineterminator="\n")
    return path


def run_phase4_pipeline(stop_cluster_if_started: bool = True) -> dict[str, Any]:
    """Build PBIR report, validate PBIP/TMDL/PBIR, reconcile DAX vs PostgreSQL, and render all 6 page screenshots."""
    cfg = load_db_settings()
    raw_before = verify_phase0_raw_integrity()
    cluster = ensure_postgres_running(cfg)

    try:
        pbir_info = build_pbir_report(REPORT_DIR)
        pbip_validation = validate_pbip_project()
        if not pbip_validation["is_valid"]:
            raise RuntimeError(f"PBIP/TMDL/PBIR validation failed: {pbip_validation['issues']}")

        reconciliation = reconcile_dax_against_postgres(cfg)
        if not reconciliation["zero_paise_variance_verified"]:
            raise RuntimeError(f"DAX-to-PostgreSQL reconciliation failed: {reconciliation}")

        screenshots = render_all_six_page_screenshots(SCREENSHOTS_PHASE4_DIR, cfg)
        raw_after = verify_phase0_raw_integrity()

        payload = {
            "pbir_build": pbir_info,
            "pbip_validation": {k: v for k, v in pbip_validation.items() if k != "measures"},
            "dax_reconciliation": reconciliation,
            "screenshots": [str(p).replace("\\", "/") for p in screenshots],
            "raw_integrity_before": raw_before,
            "raw_integrity_after": raw_after,
        }

        ARTIFACTS_PHASE4_DIR.mkdir(parents=True, exist_ok=True)
        dump_deterministic_json(payload, ARTIFACTS_PHASE4_DIR / "phase4_powerbi_audit.json")
        _write_csv(reconciliation["checks"], ARTIFACTS_PHASE4_DIR / "dax_postgres_reconciliation.csv")
        _write_csv(pbip_validation["measures"], ARTIFACTS_PHASE4_DIR / "dax_measure_catalog.csv")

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
    res = run_phase4_pipeline(stop_cluster_if_started=True)
    pv = res["pbip_validation"]
    rec = res["dax_reconciliation"]
    print(f"PBIP Validated:        valid={pv['is_valid']} ({pv['table_count']} tables, {pv['measure_count']} DAX measures, {pv['relationship_count']} rels)")
    print(f"PBIR Report Built:     {pv['visible_page_count']} visible pages + {pv['total_page_count'] - pv['visible_page_count']} support pages ({pv['total_visual_count']} visuals)")
    print(f"DAX vs PostgreSQL:     {rec['passed_checks']}/{rec['total_checks']} PASS (zero paise variance: {rec['zero_paise_variance_verified']})")
    print(f"Screenshots Rendered:  {len(res['screenshots'])} PNG files")
    print(f"Raw Integrity Intact:  {res['raw_integrity_after']['is_intact']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
