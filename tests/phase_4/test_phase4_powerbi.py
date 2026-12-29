"""Phase 4 Power BI PBIP/TMDL/PBIR integrity, DAX-to-PostgreSQL zero-paise reconciliation, and screenshot tests."""

from __future__ import annotations

from pathlib import Path

from rapidopulse.eda.extracts import verify_phase0_raw_integrity
from rapidopulse.powerbi.run_phase4 import ARTIFACTS_PHASE4_DIR, SCREENSHOTS_PHASE4_DIR
from rapidopulse.powerbi.validate_powerbi import reconcile_dax_against_postgres, validate_pbip_project


def test_pbip_tmdl_and_pbir_structure_and_governance_rules() -> None:
    res = validate_pbip_project()
    assert res["is_valid"] is True, f"PBIP validation issues: {res['issues']}"
    assert res["table_count"] == 8  # 6 dims + fact_rides + _Measures
    assert res["measure_count"] >= 35
    assert res["relationship_count"] == 7  # 6 active + 1 inactive drop role
    assert res["visible_page_count"] == 6
    assert res["total_page_count"] == 8  # 6 main + 1 drillthrough + 1 tooltip
    assert res["total_visual_count"] >= 60


def test_dax_measures_reconcile_to_postgres_with_zero_paise_variance() -> None:
    rec = reconcile_dax_against_postgres()
    assert rec["total_checks"] == 24
    assert rec["failed_checks"] == 0, f"Failed DAX reconciliation checks: {[c for c in rec['checks'] if c['status'] != 'PASS']}"
    assert rec["zero_paise_variance_verified"] is True


def test_all_six_dashboard_screenshots_and_artifacts_exist() -> None:
    expected_pngs = [
        "01_executive_overview.png",
        "02_revenue_fare_analysis.png",
        "03_service_performance.png",
        "04_locality_intelligence.png",
        "05_temporal_analysis.png",
        "06_data_quality_monitoring.png",
    ]
    for fname in expected_pngs:
        p = SCREENSHOTS_PHASE4_DIR / fname
        assert p.exists(), f"Missing dashboard screenshot: {p}"
        assert p.stat().st_size > 20_000, f"Screenshot appears unexpectedly tiny: {p}"

    native_pngs = [
        "01_executive_overview_native.png",
        "02_revenue_fare_analysis_native.png",
        "03_service_performance_native.png",
        "04_locality_intelligence_native.png",
        "05_temporal_analysis_native.png",
        "06_data_quality_monitoring_native.png",
    ]
    for fname in native_pngs:
        np = SCREENSHOTS_PHASE4_DIR / "native" / fname
        assert np.exists(), f"Missing native Power BI Desktop screenshot: {np}"
        assert np.stat().st_size > 50_000, f"Native screenshot appears unexpectedly tiny: {np}"

    assert (ARTIFACTS_PHASE4_DIR / "phase4_powerbi_audit.json").exists()
    assert (ARTIFACTS_PHASE4_DIR / "dax_postgres_reconciliation.csv").exists()
    assert (ARTIFACTS_PHASE4_DIR / "dax_measure_catalog.csv").exists()


def test_raw_source_immutability_still_intact_in_phase4() -> None:
    assert verify_phase0_raw_integrity()["is_intact"] is True
