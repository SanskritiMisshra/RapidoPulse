"""Reproducible Phase 1 pipeline runner: EDA metrics, SciPy stats, CSV/JSON exports, charts, and Excel."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import pandas as pd

from rapidopulse.eda.charts import generate_phase1_charts
from rapidopulse.eda.config import (
    ARTIFACTS_PHASE1_DIR,
    CHARTS_PHASE1_DIR,
    EXCEL_WORKBOOK_PATH,
    PRIMARY_CSV_PATH,
    RAW_DIR,
    RAW_MANIFEST_PATH,
    dump_deterministic_json,
)
from rapidopulse.eda.excel_builder import build_phase1_excel_workbook
from rapidopulse.eda.extracts import load_enriched_rides, verify_phase0_raw_integrity
from rapidopulse.eda.metrics import compute_all_phase1_metrics
from rapidopulse.eda.statistical_analysis import run_statistical_analysis


def _write_csv(records_or_df: list[dict[str, Any]] | pd.DataFrame, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    df = records_or_df if isinstance(records_or_df, pd.DataFrame) else pd.DataFrame(records_or_df)
    df.to_csv(path, index=False, lineterminator="\n")
    return path


def export_phase1_artifacts(
    metrics: dict[str, Any],
    stats_results: dict[str, Any],
    integrity_check: dict[str, Any],
    artifacts_dir: Path = ARTIFACTS_PHASE1_DIR,
) -> list[Path]:
    """Export deterministic JSON and CSV outputs for all Phase 1 analyses."""
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    # Build JSON-safe copy of metrics (dropping DataFrame object)
    metrics_json = {k: v for k, v in metrics.items()}
    loc_clean = {k: v for k, v in metrics["location_analysis"].items() if k != "all_pickup_base_localities_df"}
    metrics_json["location_analysis"] = loc_clean

    summary_payload = {
        "raw_integrity_verification": integrity_check,
        "metrics": metrics_json,
        "statistical_analysis": stats_results,
    }
    written.append(dump_deterministic_json(summary_payload, artifacts_dir / "phase1_eda_summary.json"))
    written.append(dump_deterministic_json(stats_results, artifacts_dir / "phase1_statistical_tests.json"))

    # Structured CSV tables
    written.append(_write_csv([metrics["executive_overview"]], artifacts_dir / "executive_overview.csv"))
    written.append(_write_csv(metrics["service_performance"]["by_service"], artifacts_dir / "service_performance.csv"))
    written.append(_write_csv(metrics["service_performance"]["by_service_line"], artifacts_dir / "service_line_comparison.csv"))
    written.append(_write_csv(metrics["fare_analysis"]["fare_bands"], artifacts_dir / "fare_bands.csv"))
    written.append(_write_csv(metrics["fare_analysis"]["fare_per_km_bands"], artifacts_dir / "fare_per_km_bands.csv"))
    written.append(_write_csv(metrics["temporal_analysis"]["monthly"], artifacts_dir / "temporal_monthly.csv"))
    written.append(_write_csv(metrics["temporal_analysis"]["daily"], artifacts_dir / "temporal_daily.csv"))
    written.append(_write_csv(metrics["temporal_analysis"]["hourly"], artifacts_dir / "temporal_hourly.csv"))
    written.append(_write_csv(metrics["temporal_analysis"]["day_of_week"], artifacts_dir / "temporal_day_of_week.csv"))
    written.append(_write_csv(metrics["temporal_analysis"]["weekday_vs_weekend"], artifacts_dir / "temporal_weekday_vs_weekend.csv"))
    written.append(_write_csv(metrics["location_analysis"]["all_pickup_base_localities_df"], artifacts_dir / "location_derived_base_pickups.csv"))
    written.append(_write_csv(metrics["location_analysis"]["top_base_od_corridors"], artifacts_dir / "location_top_derived_corridors.csv"))
    written.append(_write_csv(metrics["operational_analysis"]["speed_bands"], artifacts_dir / "operational_speed_bands.csv"))
    written.append(_write_csv(metrics["operational_analysis"]["speed_by_service"], artifacts_dir / "operational_speed_by_service.csv"))
    written.append(_write_csv(metrics["payment_analysis"]["overall"], artifacts_dir / "payment_overall.csv"))
    written.append(_write_csv(metrics["payment_analysis"]["by_service_completed"], artifacts_dir / "payment_by_service.csv"))
    written.append(_write_csv(metrics["data_quality_flags"], artifacts_dir / "phase1_data_quality_flags.csv"))
    written.append(_write_csv(stats_results["hypothesis_tests"], artifacts_dir / "statistical_hypothesis_tests.csv"))
    written.append(_write_csv(stats_results["distribution_and_outlier_profiles"], artifacts_dir / "distribution_outlier_profiles.csv"))

    return written


def run_phase1_pipeline(
    csv_path: Path = PRIMARY_CSV_PATH,
    artifacts_dir: Path = ARTIFACTS_PHASE1_DIR,
    charts_dir: Path = CHARTS_PHASE1_DIR,
    excel_path: Path = EXCEL_WORKBOOK_PATH,
    build_charts: bool = True,
    build_excel: bool = True,
) -> dict[str, Any]:
    """Run the full Phase 1 EDA, statistics, chart, and Excel workflow with integrity verification."""
    integrity_before = verify_phase0_raw_integrity(RAW_DIR, RAW_MANIFEST_PATH)

    df = load_enriched_rides(csv_path)
    metrics = compute_all_phase1_metrics(df)
    stats_results = run_statistical_analysis(df)

    # Hard reconciliation gate before exporting downstream deliverables
    rec = metrics["fare_analysis"]["reconciliation"]
    if not (rec["component_reconciles_exact"] and rec["all_vs_completed_reconciles_exact"] and rec["row_level_unreconciled_count"] == 0):
        raise RuntimeError(f"Financial reconciliation gate failed: {rec}")

    written_artifacts = export_phase1_artifacts(metrics, stats_results, integrity_before, artifacts_dir)
    written_charts = generate_phase1_charts(df, metrics, charts_dir) if build_charts else []
    written_excel = build_phase1_excel_workbook(metrics, stats_results, excel_path) if build_excel else None

    integrity_after = verify_phase0_raw_integrity(RAW_DIR, RAW_MANIFEST_PATH)

    return {
        "row_count": int(len(df)),
        "executive_overview": metrics["executive_overview"],
        "reconciliation": rec,
        "statistical_test_count": stats_results["test_count"],
        "written_artifacts": [str(p).replace("\\", "/") for p in written_artifacts],
        "written_charts": [str(p).replace("\\", "/") for p in written_charts],
        "excel_workbook": str(written_excel).replace("\\", "/") if written_excel else None,
        "raw_integrity_after": integrity_after,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="RapidoPulse Phase 1 Business EDA & Excel Runner")
    parser.add_argument("--no-charts", action="store_true", help="Skip chart rendering.")
    parser.add_argument("--no-excel", action="store_true", help="Skip Excel workbook generation.")
    args = parser.parse_args(argv)

    res = run_phase1_pipeline(build_charts=not args.no_charts, build_excel=not args.no_excel)
    eo = res["executive_overview"]
    print(f"Phase 1 complete: {res['row_count']:,} bookings ({eo['completed_bookings']:,} completed, {eo['cancelled_bookings']:,} cancelled)")
    print(f"Completed Gross Booking Value: INR {eo['completed_gross_fare_value_inr']:,.2f} (exact paise reconciliation: {res['reconciliation']['component_reconciles_exact']})")
    print(f"SciPy hypothesis tests executed: {res['statistical_test_count']}")
    print(f"Artifacts written: {len(res['written_artifacts'])}")
    print(f"Charts written: {len(res['written_charts'])}")
    print(f"Excel workbook: {res['excel_workbook']}")
    print(f"Raw integrity intact: {res['raw_integrity_after']['is_intact']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
