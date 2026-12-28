"""Tests for duplicate detection, missing value profiling, and data quality anomaly checks."""

from __future__ import annotations

import pandas as pd

from rapidopulse.validation.quality_audit import audit_data_quality


def test_primary_duplicate_detection(
    primary_dual_view: tuple[pd.DataFrame, pd.DataFrame],
) -> None:
    df_raw, df_typed = primary_dual_view
    dq = audit_data_quality(df_raw, df_typed, id_col="ride_id")
    assert dq["duplicates"]["exact_full_row_duplicates"] == 0
    assert dq["duplicates"]["duplicate_ride_ids"] == 0
    assert dq["duplicates"]["ride_id_format_non_compliant"] == 0


def test_primary_missing_value_and_literal_null_profiling(
    primary_dual_view: tuple[pd.DataFrame, pd.DataFrame],
) -> None:
    df_raw, df_typed = primary_dual_view
    dq = audit_data_quality(df_raw, df_typed, id_col="ride_id")

    cancelled_rows = dq["cross_field_rules"]["cancelled_rows"]
    assert cancelled_rows > 0

    # Fare columns use empty strings in raw CSV for cancelled rows; payment_method uses literal 'nan'
    for fare_col in ("ride_charge", "misc_charge", "total_fare"):
        assert dq["missingness_by_column"][fare_col]["pandas_na_count"] == cancelled_rows
        assert dq["missingness_by_column"][fare_col]["raw_empty_string_count"] == cancelled_rows

    pm = dq["missingness_by_column"]["payment_method"]
    assert pm["pandas_na_count"] == cancelled_rows
    assert pm["raw_literal_null_count"] == cancelled_rows
    assert pm["raw_literal_null_breakdown"].get("nan") == cancelled_rows


def test_synthetic_unit_duplicate_and_literal_null_detection() -> None:
    df_raw = pd.DataFrame(
        [
            {
                "services": "bike",
                "date": "2024-07-01",
                "time": "10:00:00",
                "ride_status": "completed",
                "source": "A",
                "destination": "B",
                "duration": "20",
                "ride_id": "RD0000000000000001",
                "distance": "5.0",
                "ride_charge": "100.0",
                "misc_charge": "10.0",
                "total_fare": "110.0",
                "payment_method": "GPay",
            },
            {
                "services": "bike",
                "date": "2024-07-01",
                "time": "10:00:00",
                "ride_status": "completed",
                "source": "A",
                "destination": "B",
                "duration": "20",
                "ride_id": "RD0000000000000001",
                "distance": "5.0",
                "ride_charge": "100.0",
                "misc_charge": "10.0",
                "total_fare": "110.0",
                "payment_method": "GPay",
            },
            {
                "services": "auto",
                "date": "2024-07-01",
                "time": "11:00:00",
                "ride_status": "cancelled",
                "source": "A",
                "destination": "A",
                "duration": "-5",
                "ride_id": "BAD_ID",
                "distance": "-2.0",
                "ride_charge": "",
                "misc_charge": "null",
                "total_fare": "NA",
                "payment_method": "nan",
            },
        ]
    )
    df_typed = df_raw.replace({"": pd.NA, "null": pd.NA, "NA": pd.NA, "nan": pd.NA})
    for col in ("duration", "distance", "ride_charge", "misc_charge", "total_fare"):
        df_typed[col] = pd.to_numeric(df_typed[col], errors="coerce")

    dq = audit_data_quality(df_raw, df_typed, id_col="ride_id")
    assert dq["duplicates"]["exact_full_row_duplicates"] == 1
    assert dq["duplicates"]["duplicate_ride_ids"] == 1
    assert dq["duplicates"]["ride_id_format_non_compliant"] == 1
    assert dq["numeric_checks"]["duration"]["negative_count"] == 1
    assert dq["numeric_checks"]["distance"]["negative_count"] == 1
    assert dq["missingness_by_column"]["misc_charge"]["raw_literal_null_count"] == 1
    assert dq["missingness_by_column"]["total_fare"]["raw_literal_null_count"] == 1
    assert dq["missingness_by_column"]["payment_method"]["raw_literal_null_count"] == 1
    assert dq["cross_field_rules"]["same_source_and_destination_rows"] == 1


def test_primary_numeric_non_negativity_and_category_domain(
    primary_dual_view: tuple[pd.DataFrame, pd.DataFrame],
) -> None:
    df_raw, df_typed = primary_dual_view
    dq = audit_data_quality(df_raw, df_typed, id_col="ride_id")
    for col in ("duration", "distance", "ride_charge", "misc_charge", "total_fare"):
        assert dq["numeric_checks"][col]["negative_count"] == 0
    assert dq["category_consistency"]["unexpected_services"] == []
    assert dq["category_consistency"]["unexpected_statuses"] == []
    assert dq["category_consistency"]["unexpected_payment_methods"] == []
