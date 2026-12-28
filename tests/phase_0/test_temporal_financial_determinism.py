"""Tests for date/timestamp parsing, financial reconciliation, and deterministic pipeline output."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from rapidopulse.config import RAW_PRIMARY_DIR
from rapidopulse.profiling.geographic_audit import profile_geography
from rapidopulse.profiling.temporal_audit import profile_temporal
from rapidopulse.reporting.exporter import export_phase0_artifacts
from rapidopulse.validation.financial_audit import audit_financials
from rapidopulse.validation.integrity import create_raw_manifest
from rapidopulse.validation.quality_audit import audit_data_quality
from rapidopulse.profiling.file_audit import audit_directory
from rapidopulse.profiling.schema_audit import profile_schema


def test_primary_date_parsing_and_calendar_completeness(
    primary_dual_view: tuple[pd.DataFrame, pd.DataFrame],
) -> None:
    df_raw, _ = primary_dual_view
    temp = profile_temporal(df_raw, date_col="date", time_col="time", service_col="services")
    assert temp["invalid_date_count"] == 0
    assert temp["time_audit"]["invalid_timestamp_count"] == 0
    assert temp["missing_dates_count"] == 0
    assert temp["distinct_dates_count"] == temp["calendar_span_days_inclusive"]
    assert temp["earliest_date"] <= temp["latest_date"]


def test_date_parser_detects_invalid_dates() -> None:
    df = pd.DataFrame(
        {
            "date": ["2024-07-01", "not-a-date", "2024-07-03"],
            "time": ["08:00:00", "09:00:00", "25:99:99"],
            "services": ["bike", "auto", "parcel"],
        }
    )
    temp = profile_temporal(df, date_col="date", time_col="time", service_col="services")
    assert temp["invalid_date_count"] == 1
    assert temp["time_audit"]["invalid_timestamp_count"] == 2
    assert temp["missing_dates"] == ["2024-07-02"]


def test_primary_financial_reconciliation_and_governance(
    primary_dual_view: tuple[pd.DataFrame, pd.DataFrame],
) -> None:
    _, df_typed = primary_dual_view
    fin = audit_financials(df_typed)
    rec = fin["reconciliation"]
    assert rec["exceeding_0_01_rows"] == 0
    assert rec["cancelled_rows_with_any_fare"] == 0
    assert abs(rec["sum_total_fare"] - rec["sum_ride_plus_misc"]) <= 0.01
    assert fin["platform_revenue_governance"]["commission_or_take_rate_present"] is False


def test_geographic_coordinate_check(
    primary_dual_view: tuple[pd.DataFrame, pd.DataFrame],
) -> None:
    _, df_typed = primary_dual_view
    geo = profile_geography(df_typed)
    assert geo["has_coordinates"] is False
    assert geo["external_geocoding_required"] is True
    assert geo["distinct_pickup_locations"] > 0
    assert geo["distinct_drop_locations"] > 0


def test_deterministic_audit_export_byte_for_byte(
    primary_dual_view: tuple[pd.DataFrame, pd.DataFrame],
    tmp_path: Path,
) -> None:
    df_raw, df_typed = primary_dual_view
    sample_raw = df_raw.head(500).copy()
    sample_typed = df_typed.head(500).copy()

    def _build_bundle() -> dict:
        return {
            "file_audit": audit_directory(RAW_PRIMARY_DIR, dataset_role="primary"),
            "schema_audit": profile_schema(sample_raw, sample_typed),
            "quality_audit": audit_data_quality(sample_raw, sample_typed),
            "temporal_audit": profile_temporal(sample_raw),
            "financial_audit": audit_financials(sample_typed),
            "geographic_audit": profile_geography(sample_typed),
        }

    manifest = create_raw_manifest(RAW_PRIMARY_DIR)
    out1 = tmp_path / "run1"
    out2 = tmp_path / "run2"

    files1 = export_phase0_artifacts(_build_bundle(), manifest, None, out1)
    files2 = export_phase0_artifacts(_build_bundle(), manifest, None, out2)

    assert [p.name for p in files1] == [p.name for p in files2]
    for p1, p2 in zip(files1, files2):
        assert p1.read_bytes() == p2.read_bytes(), f"Non-deterministic output detected in {p1.name}"
