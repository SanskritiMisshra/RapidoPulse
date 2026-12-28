"""Schema-level profiling for tabular datasets (raw string vs typed views)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from rapidopulse.config import LITERAL_NULL_TOKENS


def load_csv_dual_view(path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load a CSV both as raw untouched strings and as pandas-typed values."""
    df_raw = pd.read_csv(path, dtype=str, keep_default_na=False)
    df_typed = pd.read_csv(path, keep_default_na=True)
    return df_raw, df_typed


def _classify_column_role(col_name: str, raw_series: pd.Series, typed_series: pd.Series) -> str:
    lower = col_name.lower()
    if "id" in lower and raw_series.nunique(dropna=True) == len(raw_series):
        return "identifier_candidate_pk"
    if "date" in lower:
        return "date"
    if "time" in lower and "tat" not in lower:
        return "time"
    if pd.api.types.is_numeric_dtype(typed_series):
        return "numeric_continuous" if pd.api.types.is_float_dtype(typed_series) else "numeric_discrete"
    n_unique = int(typed_series.dropna().nunique())
    if n_unique <= 20:
        return "categorical_low_cardinality"
    return "categorical_high_cardinality"


def profile_schema(
    df_raw: pd.DataFrame,
    df_typed: pd.DataFrame,
    column_metadata: dict[str, dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Profile all columns: names, dtypes, cardinality, keys, patterns, units, and ambiguity."""
    n_rows = int(len(df_raw))
    col_profiles: list[dict[str, Any]] = []
    candidate_pks: list[str] = []
    candidate_fks: list[dict[str, Any]] = []
    date_time_cols: list[str] = []
    numeric_cols: list[str] = []
    categorical_cols: list[str] = []

    for col in df_raw.columns:
        raw_s = df_raw[col].astype(str)
        typed_s = df_typed[col]

        stripped = raw_s.str.strip()
        lower_stripped = stripped.str.lower()

        empty_count = int((stripped == "").sum())
        literal_null_mask = lower_stripped.isin(LITERAL_NULL_TOKENS - {""})
        literal_null_count = int(literal_null_mask.sum())
        literal_null_examples = (
            raw_s[literal_null_mask].value_counts().head(5).to_dict() if literal_null_count else {}
        )
        pandas_null_count = int(typed_s.isna().sum())
        effective_non_null = typed_s.dropna()
        distinct_non_null = int(effective_non_null.nunique())
        uniqueness_ratio = round(distinct_non_null / n_rows, 6) if n_rows else 0.0

        has_leading_trailing_ws = int((raw_s != stripped).sum())
        col_name_ws = col != col.strip()

        role = _classify_column_role(col, raw_s, typed_s)
        if role in {"date", "time"}:
            date_time_cols.append(col)
        elif role.startswith("numeric"):
            numeric_cols.append(col)
        else:
            categorical_cols.append(col)

        if pandas_null_count == 0 and empty_count == 0 and literal_null_count == 0 and distinct_non_null == n_rows:
            candidate_pks.append(col)
        elif role.startswith("categorical") and 1 < distinct_non_null < n_rows:
            candidate_fks.append(
                {
                    "column": col,
                    "distinct_values": distinct_non_null,
                    "role": "dimension_lookup_candidate",
                }
            )

        sample_vals = sorted({str(v) for v in effective_non_null.head(50).tolist()})[:5]
        numeric_summary: dict[str, Any] | None = None
        if pd.api.types.is_numeric_dtype(typed_s) and len(effective_non_null) > 0:
            vals = effective_non_null.astype(float)
            numeric_summary = {
                "min": round(float(vals.min()), 4),
                "p05": round(float(np.percentile(vals, 5)), 4),
                "p25": round(float(np.percentile(vals, 25)), 4),
                "median": round(float(np.percentile(vals, 50)), 4),
                "mean": round(float(vals.mean()), 4),
                "std": round(float(vals.std(ddof=1)), 4),
                "p75": round(float(np.percentile(vals, 75)), 4),
                "p95": round(float(np.percentile(vals, 95)), 4),
                "max": round(float(vals.max()), 4),
            }

        top_values = None
        if distinct_non_null <= 25:
            vc = effective_non_null.astype(str).value_counts()
            top_values = {
                k: {"count": int(v), "pct_of_rows": round(100.0 * int(v) / n_rows, 4)}
                for k, v in sorted(vc.items(), key=lambda kv: (-kv[1], kv[0]))
            }

        extra_meta = (column_metadata or {}).get(col, {})
        col_profiles.append(
            {
                "column_name": col,
                "column_name_has_whitespace": col_name_ws,
                "pandas_dtype": str(typed_s.dtype),
                "semantic_role": role,
                "row_count": n_rows,
                "pandas_null_count": pandas_null_count,
                "pandas_null_pct": round(100.0 * pandas_null_count / n_rows, 4) if n_rows else 0.0,
                "raw_empty_string_count": empty_count,
                "raw_literal_null_token_count": literal_null_count,
                "raw_literal_null_tokens": {str(k): int(v) for k, v in sorted(literal_null_examples.items())},
                "distinct_non_null_count": distinct_non_null,
                "uniqueness_ratio": uniqueness_ratio,
                "values_with_leading_or_trailing_whitespace": has_leading_trailing_ws,
                "sample_values": sample_vals,
                "numeric_summary": numeric_summary,
                "value_distribution": top_values,
                "unit_or_currency_assumption": extra_meta.get("unit", "unspecified"),
                "ambiguity_note": extra_meta.get("ambiguity", "none documented"),
            }
        )

    # Check ID format pattern if ride_id exists
    id_pattern_check = None
    if "ride_id" in df_raw.columns:
        pat = re.compile(r"^RD\d{16}$")
        matches = df_raw["ride_id"].astype(str).str.match(pat)
        id_pattern_check = {
            "column": "ride_id",
            "expected_regex": r"^RD\d{16}$",
            "matching_rows": int(matches.sum()),
            "non_matching_rows": int((~matches).sum()),
        }

    return {
        "row_count": n_rows,
        "column_count": int(len(df_raw.columns)),
        "original_columns": list(df_raw.columns),
        "candidate_primary_keys": candidate_pks,
        "candidate_foreign_keys_or_dimensions": candidate_fks,
        "date_and_time_columns": date_time_cols,
        "numeric_columns": numeric_cols,
        "categorical_columns": categorical_cols,
        "id_pattern_check": id_pattern_check,
        "columns": col_profiles,
    }
