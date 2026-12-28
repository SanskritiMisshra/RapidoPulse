"""Independent read-only audit of the secondary GitHub reference workbook (never combined with primary)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import openpyxl
import pandas as pd

from rapidopulse.config import LITERAL_NULL_TOKENS
from rapidopulse.profiling.file_audit import audit_file


def profile_secondary_workbook(xlsx_path: Path) -> dict[str, Any]:
    """Profile the secondary GitHub Excel workbook strictly in isolation from the primary dataset."""
    file_info = audit_file(xlsx_path, base_dir=xlsx_path.parent)

    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    sheet_names = list(wb.sheetnames)
    wb.close()

    # Main booking sheet is the largest sheet (expected 'July')
    main_sheet = max(
        file_info["sheet_profiles"],
        key=lambda sp: sp["row_count"],
    )["sheet_name"]

    df_raw = pd.read_excel(xlsx_path, sheet_name=main_sheet, dtype=str, keep_default_na=False)
    df_typed = pd.read_excel(xlsx_path, sheet_name=main_sheet)

    n_rows = int(len(df_raw))
    columns_summary: list[dict[str, Any]] = []
    for col in df_raw.columns:
        raw_s = df_raw[col].astype(str)
        lower_s = raw_s.str.strip().str.lower()
        empty_cnt = int((lower_s == "").sum())
        lit_null_cnt = int(lower_s.isin(LITERAL_NULL_TOKENS - {""}).sum())
        lit_tokens = (
            {str(k): int(v) for k, v in raw_s[lower_s.isin(LITERAL_NULL_TOKENS - {""})].value_counts().head(5).items()}
            if lit_null_cnt
            else {}
        )
        effective_s = raw_s[~lower_s.isin(LITERAL_NULL_TOKENS)]
        columns_summary.append(
            {
                "column_name": str(col),
                "pandas_dtype": str(df_typed[col].dtype),
                "empty_count": empty_cnt,
                "literal_null_count": lit_null_cnt,
                "literal_null_tokens": lit_tokens,
                "effective_missing_pct": round(100.0 * (empty_cnt + lit_null_cnt) / n_rows, 4) if n_rows else 0.0,
                "distinct_non_null": int(effective_s.nunique()),
            }
        )

    # Extract key domain distributions if present
    def _clean_vc(col_name: str, limit: int = 15) -> dict[str, int] | None:
        if col_name not in df_raw.columns:
            return None
        s = df_raw[col_name].astype(str).str.strip()
        s = s[~s.str.lower().isin(LITERAL_NULL_TOKENS)]
        return {str(k): int(v) for k, v in s.value_counts().head(limit).items()}

    # Date range
    date_summary = None
    if "Date" in df_typed.columns:
        dt = pd.to_datetime(df_typed["Date"], errors="coerce")
        valid_dt = dt.dropna()
        if len(valid_dt):
            date_summary = {
                "earliest": valid_dt.min().isoformat(sep=" "),
                "latest": valid_dt.max().isoformat(sep=" "),
                "distinct_dates": int(valid_dt.dt.normalize().nunique()),
                "invalid_dates": int(dt.isna().sum()),
            }

    # Financial & distance correlations on successful bookings
    corr_summary = None
    if {"Booking_Value", "Ride_Distance", "Booking_Status"}.issubset(df_typed.columns):
        bv = pd.to_numeric(df_typed["Booking_Value"], errors="coerce")
        rd = pd.to_numeric(df_typed["Ride_Distance"], errors="coerce")
        status = df_raw["Booking_Status"].astype(str).str.strip()
        completed = (status == "Success") & bv.notna() & rd.notna()
        cancelled_with_bv = int(((status != "Success") & bv.notna() & (bv > 0)).sum())
        corr_r = None
        if completed.sum() > 2:
            corr_r = round(float(np.corrcoef(bv[completed], rd[completed])[0, 1]), 6)
        corr_summary = {
            "booking_value_non_null_rows": int(bv.notna().sum()),
            "cancelled_or_unsuccessful_with_positive_booking_value": cancelled_with_bv,
            "completed_booking_value_vs_distance_pearson_r": corr_r,
            "booking_value_min": round(float(bv.min()), 2) if bv.notna().any() else None,
            "booking_value_max": round(float(bv.max()), 2) if bv.notna().any() else None,
            "ride_distance_min": round(float(rd.min()), 2) if rd.notna().any() else None,
            "ride_distance_max": round(float(rd.max()), 2) if rd.notna().any() else None,
        }

    # Customer & booking ID uniqueness
    id_summary = {}
    for col in ("Booking_ID", "Customer_ID"):
        if col in df_raw.columns:
            s = df_raw[col].astype(str).str.strip()
            id_summary[col] = {
                "distinct_count": int(s.nunique()),
                "duplicate_rows": int(len(s) - s.nunique()),
                "avg_rows_per_id": round(len(s) / max(1, s.nunique()), 4),
            }

    return {
        "file_info": file_info,
        "sheet_names": sheet_names,
        "main_data_sheet": main_sheet,
        "row_count": n_rows,
        "column_count": int(len(df_raw.columns)),
        "exact_duplicate_rows": int(df_raw.duplicated().sum()),
        "columns": columns_summary,
        "date_summary": date_summary,
        "id_summary": id_summary,
        "booking_status_distribution": _clean_vc("Booking_Status"),
        "vehicle_type_distribution": _clean_vc("Vehicle_Type"),
        "payment_method_distribution": _clean_vc("Payment_Method"),
        "canceled_by_customer_reasons": _clean_vc("Canceled_Rides_by_Customer"),
        "canceled_by_driver_reasons": _clean_vc("Canceled_Rides_by_Driver"),
        "incomplete_rides_reasons": _clean_vc("Incomplete_Rides_Reason"),
        "pickup_location_distinct": int(df_raw["Pickup_Location"].nunique()) if "Pickup_Location" in df_raw.columns else None,
        "drop_location_distinct": int(df_raw["Drop_Location"].nunique()) if "Drop_Location" in df_raw.columns else None,
        "financial_and_distance_diagnostics": corr_summary,
        "has_driver_id_column": any("driver_id" in c.lower() for c in df_raw.columns),
        "has_customer_id_column": "Customer_ID" in df_raw.columns,
        "has_coordinates": any(
            any(k in c.lower() for k in ("lat", "lon", "lng", "coord")) for c in df_raw.columns
        ),
    }
