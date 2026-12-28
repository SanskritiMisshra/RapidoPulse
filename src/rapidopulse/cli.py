"""Reproducible CLI entrypoint for RapidoPulse Phase 0 profiling and validation."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from rapidopulse.config import (
    ARTIFACTS_PHASE0_DIR,
    CHARTS_PHASE0_DIR,
    RAW_DIR,
    RAW_PRIMARY_DIR,
    RAW_SECONDARY_DIR,
)
from rapidopulse.profiling.file_audit import audit_directory
from rapidopulse.profiling.geographic_audit import profile_geography
from rapidopulse.profiling.schema_audit import load_csv_dual_view, profile_schema
from rapidopulse.profiling.secondary_audit import profile_secondary_workbook
from rapidopulse.profiling.temporal_audit import profile_temporal
from rapidopulse.reporting.charts import generate_phase0_charts
from rapidopulse.reporting.exporter import export_phase0_artifacts
from rapidopulse.validation.financial_audit import audit_financials
from rapidopulse.validation.integrity import create_raw_manifest, verify_raw_immutability
from rapidopulse.validation.quality_audit import audit_data_quality

PRIMARY_COLUMN_METADATA: dict[str, dict[str, str]] = {
    "services": {"unit": "categorical_label", "ambiguity": "Mixes passenger transport with parcel delivery."},
    "date": {"unit": "ISO-8601 YYYY-MM-DD", "ambiguity": "Timezone unspecified (assumed IST/Asia/Kolkata)."},
    "time": {
        "unit": "HH:MM:SS.ffffff",
        "ambiguity": "Published doc states HH:MM:SS; raw data contains constant microsecond suffix.",
    },
    "ride_status": {
        "unit": "categorical_label",
        "ambiguity": "Only 'completed'/'cancelled'; lacks actor attribution (customer vs driver) or no-driver status.",
    },
    "source": {
        "unit": "free_text_location",
        "ambiguity": "Synthetic locality + suffix combinations; no coordinates or standardized zone ID.",
    },
    "destination": {
        "unit": "free_text_location",
        "ambiguity": "Synthetic locality + suffix combinations; no coordinates or standardized zone ID.",
    },
    "duration": {
        "unit": "minutes (assumed from Kaggle card)",
        "ambiguity": "Populated for cancelled rides; statistically independent of distance.",
    },
    "ride_id": {"unit": "string identifier (^RD\\d{16}$)", "ambiguity": "No customer_id or driver_id present."},
    "distance": {
        "unit": "kilometers (assumed from Kaggle card)",
        "ambiguity": "Populated for cancelled rides; independent of OD pair, duration, and fare.",
    },
    "ride_charge": {
        "unit": "INR (assumed; currency not encoded)",
        "ambiguity": "Null for cancelled rides; independent of distance, duration, and service tier.",
    },
    "misc_charge": {
        "unit": "INR (assumed; currency not encoded)",
        "ambiguity": "Described as tolls/surcharges; uniform 0-50 regardless of service or route.",
    },
    "total_fare": {
        "unit": "INR (assumed; currency not encoded)",
        "ambiguity": "Gross customer fare (ride_charge + misc_charge), NOT Rapido net revenue.",
    },
    "payment_method": {
        "unit": "categorical_label",
        "ambiguity": "Only 4 digital options (no Cash/Cards); cancelled rows store literal string 'nan'.",
    },
}


def run_phase0_audit(
    primary_dir: Path = RAW_PRIMARY_DIR,
    secondary_dir: Path = RAW_SECONDARY_DIR,
    artifacts_dir: Path = ARTIFACTS_PHASE0_DIR,
    charts_dir: Path = CHARTS_PHASE0_DIR,
    generate_charts: bool = True,
) -> dict[str, Any]:
    """Execute the full deterministic Phase 0 audit pipeline without modifying raw data."""
    manifest_before = create_raw_manifest(RAW_DIR)

    file_audit = audit_directory(primary_dir, dataset_role="primary")
    csv_files = [f for f in file_audit["files"] if f["format"] == "csv"]
    if not csv_files:
        raise FileNotFoundError(f"No primary CSV file found in {primary_dir}")
    primary_csv = primary_dir / csv_files[0]["relative_path"]

    df_raw, df_typed = load_csv_dual_view(primary_csv)
    schema_audit = profile_schema(df_raw, df_typed, column_metadata=PRIMARY_COLUMN_METADATA)
    quality_audit = audit_data_quality(df_raw, df_typed, id_col="ride_id")
    temporal_audit = profile_temporal(df_raw, date_col="date", time_col="time", service_col="services")
    financial_audit = audit_financials(df_typed)
    geographic_audit = profile_geography(
        df_typed, source_col="source", dest_col="destination", distance_col="distance"
    )

    # Secondary dataset audited strictly independently (never combined with primary)
    secondary_audit = None
    xlsx_candidates = sorted(secondary_dir.glob("*.xlsx")) if secondary_dir.exists() else []
    if xlsx_candidates:
        secondary_audit = profile_secondary_workbook(xlsx_candidates[0])

    immutability_check = verify_raw_immutability(RAW_DIR, manifest_before)
    if not immutability_check["is_intact"]:
        raise RuntimeError(f"Raw data integrity violation detected: {immutability_check}")

    audit_bundle: dict[str, Any] = {
        "file_audit": file_audit,
        "schema_audit": schema_audit,
        "quality_audit": quality_audit,
        "temporal_audit": temporal_audit,
        "financial_audit": financial_audit,
        "geographic_audit": geographic_audit,
        "raw_immutability_check": immutability_check,
    }

    written_artifacts = export_phase0_artifacts(
        audit_bundle=audit_bundle,
        raw_manifest=manifest_before,
        secondary_audit=secondary_audit,
        artifacts_dir=artifacts_dir,
    )

    written_charts: list[Path] = []
    if generate_charts:
        written_charts = generate_phase0_charts(df_typed, audit_bundle, charts_dir)

    return {
        "audit_bundle": audit_bundle,
        "secondary_audit": secondary_audit,
        "raw_manifest": manifest_before,
        "written_artifacts": [str(p).replace("\\", "/") for p in written_artifacts],
        "written_charts": [str(p).replace("\\", "/") for p in written_charts],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="RapidoPulse Phase 0 Audit CLI")
    parser.add_argument(
        "--no-charts",
        action="store_true",
        help="Skip chart rendering and generate JSON/CSV artifacts only.",
    )
    args = parser.parse_args(argv)
    result = run_phase0_audit(generate_charts=not args.no_charts)
    sa = result["audit_bundle"]["schema_audit"]
    ta = result["audit_bundle"]["temporal_audit"]
    print(f"Phase 0 audit complete: {sa['row_count']:,} rows x {sa['column_count']} cols")
    print(f"Date range: {ta['earliest_date']} to {ta['latest_date']} ({ta['distinct_dates_count']} distinct dates)")
    print(f"Raw integrity intact: {result['audit_bundle']['raw_immutability_check']['is_intact']}")
    print(f"Artifacts written: {len(result['written_artifacts'])}")
    print(f"Charts written: {len(result['written_charts'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
