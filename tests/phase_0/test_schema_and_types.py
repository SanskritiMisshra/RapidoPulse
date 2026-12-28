"""Tests for schema consistency, candidate primary key, and data type validation."""

from __future__ import annotations

import pandas as pd

from rapidopulse.profiling.schema_audit import profile_schema

EXPECTED_COLUMNS = [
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


def test_primary_schema_columns_match_expected(
    primary_dual_view: tuple[pd.DataFrame, pd.DataFrame],
) -> None:
    df_raw, df_typed = primary_dual_view
    schema = profile_schema(df_raw, df_typed)
    assert schema["column_count"] == 13
    assert schema["original_columns"] == EXPECTED_COLUMNS
    assert "ride_id" in schema["candidate_primary_keys"]
    assert schema["id_pattern_check"]["non_matching_rows"] == 0


def test_primary_column_type_validation(
    primary_dual_view: tuple[pd.DataFrame, pd.DataFrame],
) -> None:
    _, df_typed = primary_dual_view
    assert pd.api.types.is_integer_dtype(df_typed["duration"])
    assert pd.api.types.is_float_dtype(df_typed["distance"])
    assert pd.api.types.is_float_dtype(df_typed["ride_charge"])
    assert pd.api.types.is_float_dtype(df_typed["misc_charge"])
    assert pd.api.types.is_float_dtype(df_typed["total_fare"])
    for cat_col in ("services", "ride_status", "source", "destination", "payment_method"):
        assert pd.api.types.is_string_dtype(df_typed[cat_col]) or df_typed[cat_col].dtype == object


def test_no_column_names_have_leading_or_trailing_whitespace(
    primary_dual_view: tuple[pd.DataFrame, pd.DataFrame],
) -> None:
    df_raw, df_typed = primary_dual_view
    schema = profile_schema(df_raw, df_typed)
    assert all(not c["column_name_has_whitespace"] for c in schema["columns"])
