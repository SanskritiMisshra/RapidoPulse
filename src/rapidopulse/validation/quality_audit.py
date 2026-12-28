"""Comprehensive data quality audit: missingness, literal nulls, duplicates, anomalies, outliers."""

from __future__ import annotations

import re
from typing import Any

import numpy as np
import pandas as pd

from rapidopulse.config import LITERAL_NULL_TOKENS

EXPECTED_SERVICES = frozenset({"bike", "bike lite", "cab economy", "auto", "parcel"})
EXPECTED_STATUSES = frozenset({"completed", "cancelled"})
EXPECTED_PAYMENTS = frozenset({"Amazon Pay", "QR scan", "GPay", "Paytm"})


def _numeric_outliers(series: pd.Series) -> dict[str, Any]:
    s = pd.to_numeric(series, errors="coerce").dropna().astype(float)
    if len(s) == 0:
        return {
            "count": 0,
            "negative_count": 0,
            "zero_count": 0,
            "iqr_1_5_low": 0,
            "iqr_1_5_high": 0,
            "iqr_3_0_extreme": 0,
            "zscore_gt_3": 0,
        }
    q1 = float(np.percentile(s, 25))
    q3 = float(np.percentile(s, 75))
    iqr = q3 - q1
    lower_15 = q1 - 1.5 * iqr
    upper_15 = q3 + 1.5 * iqr
    lower_30 = q1 - 3.0 * iqr
    upper_30 = q3 + 3.0 * iqr
    mean = float(s.mean())
    std = float(s.std(ddof=1)) if len(s) > 1 else 0.0
    z_outliers = int(((s - mean).abs() > 3.0 * std).sum()) if std > 0 else 0

    return {
        "count": int(len(s)),
        "negative_count": int((s < 0).sum()),
        "zero_count": int((s == 0).sum()),
        "q1": round(q1, 4),
        "q3": round(q3, 4),
        "iqr": round(iqr, 4),
        "iqr_1_5_lower_fence": round(lower_15, 4),
        "iqr_1_5_upper_fence": round(upper_15, 4),
        "iqr_1_5_low": int((s < lower_15).sum()),
        "iqr_1_5_high": int((s > upper_15).sum()),
        "iqr_3_0_extreme": int(((s < lower_30) | (s > upper_30)).sum()),
        "zscore_gt_3": z_outliers,
    }


def audit_data_quality(
    df_raw: pd.DataFrame,
    df_typed: pd.DataFrame,
    id_col: str = "ride_id",
) -> dict[str, Any]:
    """Audit primary dataset quality without mutating or deleting any records."""
    n_rows = int(len(df_raw))

    # 1. Missing values & literal null tokens per column
    missingness_by_column: dict[str, dict[str, Any]] = {}
    for col in df_raw.columns:
        raw_s = df_raw[col].astype(str)
        stripped = raw_s.str.strip()
        lower_s = stripped.str.lower()

        empty_cnt = int((stripped == "").sum())
        lit_mask = lower_s.isin(LITERAL_NULL_TOKENS - {""})
        lit_cnt = int(lit_mask.sum())
        lit_breakdown = (
            {str(k): int(v) for k, v in raw_s[lit_mask].value_counts().items()} if lit_cnt else {}
        )
        pandas_na = int(df_typed[col].isna().sum())
        missingness_by_column[col] = {
            "pandas_na_count": pandas_na,
            "pandas_na_pct": round(100.0 * pandas_na / n_rows, 4) if n_rows else 0.0,
            "raw_empty_string_count": empty_cnt,
            "raw_literal_null_count": lit_cnt,
            "raw_literal_null_breakdown": lit_breakdown,
            "whitespace_padded_count": int((raw_s != stripped).sum()),
        }

    # 2. Duplicate records and duplicate IDs
    exact_full_row_dups = int(df_raw.duplicated().sum())
    dup_ride_ids = int(df_raw[id_col].duplicated().sum()) if id_col in df_raw.columns else 0
    non_id_cols = [c for c in df_raw.columns if c != id_col]
    dup_excluding_id = int(df_raw.duplicated(subset=non_id_cols).sum())

    # 3. Date & timestamp validation
    parsed_date = pd.to_datetime(df_raw["date"], format="%Y-%m-%d", errors="coerce")
    combined_ts = pd.to_datetime(
        df_raw["date"].astype(str) + " " + df_raw["time"].astype(str),
        format="mixed",
        errors="coerce",
    )
    invalid_dates = int(parsed_date.isna().sum())
    invalid_timestamps = int(combined_ts.isna().sum())
    # Check impossible hours/minutes/seconds or dates after dataset publication (2024-08-16)
    pub_cutoff = pd.Timestamp("2024-08-17")
    post_publication_dates = int((parsed_date > pub_cutoff).sum())

    # 4. Numeric sanity & outliers
    numeric_cols = [c for c in ("duration", "distance", "ride_charge", "misc_charge", "total_fare") if c in df_typed.columns]
    numeric_checks = {col: _numeric_outliers(df_typed[col]) for col in numeric_cols}

    # Floating-point string serialization artifact check (e.g., 364.34999999999997)
    float_precision_artifacts = {}
    for col in ("distance", "ride_charge", "misc_charge", "total_fare"):
        if col in df_raw.columns:
            raw_s = df_raw[col].astype(str).str.strip()
            more_than_2dp = raw_s.str.match(r"^-?\d+\.\d{3,}$")
            float_precision_artifacts[col] = {
                "rows_with_gt_2_decimal_places": int(more_than_2dp.sum()),
                "sample_values": raw_s[more_than_2dp].head(5).tolist(),
            }

    # 5. Physical plausibility: implied average speed km/h = distance / (duration / 60)
    dist = pd.to_numeric(df_typed["distance"], errors="coerce")
    dur = pd.to_numeric(df_typed["duration"], errors="coerce")
    valid_kin = dist.notna() & dur.notna() & (dur > 0)
    speed_kmh = pd.Series(np.nan, index=df_typed.index, dtype=float)
    speed_kmh.loc[valid_kin] = dist.loc[valid_kin] / (dur.loc[valid_kin] / 60.0)
    valid_speeds = speed_kmh.dropna()

    speed_by_service = {}
    for svc, grp in valid_speeds.groupby(df_typed.loc[valid_speeds.index, "services"]):
        speed_by_service[str(svc)] = {
            "count": int(len(grp)),
            "min_kmh": round(float(grp.min()), 2),
            "median_kmh": round(float(grp.median()), 2),
            "mean_kmh": round(float(grp.mean()), 2),
            "p95_kmh": round(float(np.percentile(grp, 95)), 2),
            "max_kmh": round(float(grp.max()), 2),
            "gt_60_kmh_count": int((grp > 60.0).sum()),
            "gt_60_kmh_pct": round(100.0 * int((grp > 60.0).sum()) / len(grp), 2),
            "gt_100_kmh_count": int((grp > 100.0).sum()),
            "lt_3_kmh_count": int((grp < 3.0).sum()),
        }

    if valid_kin.sum() >= 2 and dist[valid_kin].nunique() > 1 and dur[valid_kin].nunique() > 1:
        dist_dur_r: float | None = round(float(np.corrcoef(dist[valid_kin], dur[valid_kin])[0, 1]), 6)
    else:
        dist_dur_r = None

    kinematic_plausibility = {
        "valid_rows": int(len(valid_speeds)),
        "min_speed_kmh": round(float(valid_speeds.min()), 2),
        "median_speed_kmh": round(float(valid_speeds.median()), 2),
        "mean_speed_kmh": round(float(valid_speeds.mean()), 2),
        "p95_speed_kmh": round(float(np.percentile(valid_speeds, 95)), 2),
        "max_speed_kmh": round(float(valid_speeds.max()), 2),
        "rows_speed_gt_60_kmh": int((valid_speeds > 60.0).sum()),
        "rows_speed_gt_60_kmh_pct": round(100.0 * int((valid_speeds > 60.0).sum()) / len(valid_speeds), 2),
        "rows_speed_gt_80_kmh": int((valid_speeds > 80.0).sum()),
        "rows_speed_gt_80_kmh_pct": round(100.0 * int((valid_speeds > 80.0).sum()) / len(valid_speeds), 2),
        "rows_speed_gt_100_kmh": int((valid_speeds > 100.0).sum()),
        "rows_speed_gt_100_kmh_pct": round(100.0 * int((valid_speeds > 100.0).sum()) / len(valid_speeds), 2),
        "rows_speed_lt_3_kmh": int((valid_speeds < 3.0).sum()),
        "rows_speed_lt_3_kmh_pct": round(100.0 * int((valid_speeds < 3.0).sum()) / len(valid_speeds), 2),
        "distance_duration_pearson_r": dist_dur_r,
        "by_service": speed_by_service,
    }

    # 6. Category consistency & unexpected values
    svc_vals = set(df_typed["services"].dropna().astype(str).unique())
    status_vals = set(df_typed["ride_status"].dropna().astype(str).unique())
    pay_vals = set(df_typed["payment_method"].dropna().astype(str).unique())

    category_consistency = {
        "services_observed": sorted(svc_vals),
        "unexpected_services": sorted(svc_vals - EXPECTED_SERVICES),
        "missing_expected_services": sorted(EXPECTED_SERVICES - svc_vals),
        "services_case_collisions": len(svc_vals) - len({s.lower().strip() for s in svc_vals}),
        "statuses_observed": sorted(status_vals),
        "unexpected_statuses": sorted(status_vals - EXPECTED_STATUSES),
        "payment_methods_observed": sorted(pay_vals),
        "unexpected_payment_methods": sorted(pay_vals - EXPECTED_PAYMENTS),
        "payment_methods_case_collisions": len(pay_vals) - len({s.lower().strip() for s in pay_vals}),
        "payment_method_contains_cash": any("cash" in p.lower() for p in pay_vals),
    }

    # 7. Cross-field conditional rules (status vs fare/payment/distance/duration)
    is_completed = df_typed["ride_status"] == "completed"
    is_cancelled = df_typed["ride_status"] == "cancelled"

    cross_field_rules = {
        "completed_rows": int(is_completed.sum()),
        "cancelled_rows": int(is_cancelled.sum()),
        "completed_missing_ride_charge": int((is_completed & df_typed["ride_charge"].isna()).sum()),
        "completed_missing_misc_charge": int((is_completed & df_typed["misc_charge"].isna()).sum()),
        "completed_missing_total_fare": int((is_completed & df_typed["total_fare"].isna()).sum()),
        "completed_missing_payment_method": int((is_completed & df_typed["payment_method"].isna()).sum()),
        "cancelled_with_non_null_ride_charge": int((is_cancelled & df_typed["ride_charge"].notna()).sum()),
        "cancelled_with_non_null_misc_charge": int((is_cancelled & df_typed["misc_charge"].notna()).sum()),
        "cancelled_with_non_null_total_fare": int((is_cancelled & df_typed["total_fare"].notna()).sum()),
        "cancelled_with_non_null_payment_method": int((is_cancelled & df_typed["payment_method"].notna()).sum()),
        "cancelled_with_raw_literal_nan_payment": int(
            (is_cancelled & (df_raw["payment_method"].astype(str).str.strip().str.lower() == "nan")).sum()
        ),
        "cancelled_with_non_null_distance": int((is_cancelled & df_typed["distance"].notna()).sum()),
        "cancelled_with_non_null_duration": int((is_cancelled & df_typed["duration"].notna()).sum()),
        "same_source_and_destination_rows": int(
            (df_typed["source"].astype(str) == df_typed["destination"].astype(str)).sum()
        ),
    }

    # 8. Ride ID regex validation
    id_regex = re.compile(r"^RD\d{16}$")
    id_valid = df_raw[id_col].astype(str).str.match(id_regex) if id_col in df_raw.columns else pd.Series(dtype=bool)

    return {
        "row_count": n_rows,
        "missingness_by_column": missingness_by_column,
        "duplicates": {
            "exact_full_row_duplicates": exact_full_row_dups,
            "duplicate_ride_ids": dup_ride_ids,
            "duplicate_rows_excluding_ride_id": dup_excluding_id,
            "ride_id_format_non_compliant": int((~id_valid).sum()) if len(id_valid) else 0,
        },
        "temporal_validity": {
            "invalid_dates": invalid_dates,
            "invalid_timestamps": invalid_timestamps,
            "dates_after_kaggle_publication_2024_08_16": post_publication_dates,
        },
        "numeric_checks": numeric_checks,
        "float_precision_artifacts": float_precision_artifacts,
        "kinematic_plausibility": kinematic_plausibility,
        "category_consistency": category_consistency,
        "cross_field_rules": cross_field_rules,
    }
