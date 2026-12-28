"""Non-destructive extraction and analytical feature/flag enrichment for Phase 1."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from rapidopulse.eda.config import (
    COMPLETE_CALENDAR_MONTHS,
    FARE_PER_KM_HIGH,
    FARE_PER_KM_LOW,
    FICTIONAL_NON_BANGALORE_SUFFIXES,
    LOGISTICS_SERVICES,
    PAYMENT_NOT_APPLICABLE_LABEL,
    PRIMARY_CSV_PATH,
    RAW_DIR,
    RAW_MANIFEST_PATH,
    SPEED_EXTREME_KMH,
    SPEED_HIGH_KMH,
    SPEED_LOW_KMH,
    to_paise,
)
from rapidopulse.validation.integrity import verify_raw_immutability

_STAGE_BLOCK_RE = re.compile(r"^(?P<base>.+?)\s+(?P<suffix>\d+(?:st|nd|rd|th)\s+(?:Stage|Block))$")


def verify_phase0_raw_integrity(
    raw_dir: Path = RAW_DIR,
    manifest_path: Path = RAW_MANIFEST_PATH,
) -> dict[str, Any]:
    """Verify raw source immutability against the Phase 0 SHA-256 manifest."""
    if not manifest_path.exists():
        raise FileNotFoundError(f"Phase 0 integrity manifest missing: {manifest_path}")
    expected = json.loads(manifest_path.read_text(encoding="utf-8"))
    check = verify_raw_immutability(raw_dir, expected)
    if not check["is_intact"]:
        raise RuntimeError(f"Raw data integrity check failed: {check}")
    return check


def parse_derived_location(raw_location: str) -> tuple[str, str]:
    """Deterministically split a synthetic location string into (derived_base_locality, suffix)."""
    text = str(raw_location).strip()
    m = _STAGE_BLOCK_RE.match(text)
    if m:
        return m.group("base"), m.group("suffix")
    parts = text.rsplit(" ", 1)
    if len(parts) == 2:
        return parts[0], parts[1]
    return text, ""


def _hour_to_day_part(hour: int) -> str:
    if 0 <= hour <= 5:
        return "Late Night (00-05)"
    if 6 <= hour <= 11:
        return "Morning (06-11)"
    if 12 <= hour <= 17:
        return "Afternoon (12-17)"
    return "Evening (18-23)"


def load_enriched_rides(csv_path: Path = PRIMARY_CSV_PATH) -> pd.DataFrame:
    """Load rides_data.csv read-only and attach exact paise amounts, derived attributes, and quality flags.

    All 50,000 source records are preserved; zero rows are dropped.
    """
    df_raw = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    df = df_raw.copy()

    # Preserve raw string flags before numeric/null coercion
    df["payment_method_is_literal_nan"] = (
        df_raw["payment_method"].str.strip().str.lower() == "nan"
    )
    df["total_fare_has_float_drift"] = (
        df_raw["total_fare"].str.strip().str.match(r"^-?\d+\.\d{3,}$")
    )

    # Exact integer paise monetary columns (avoids IEEE 754 drift in aggregations)
    df["ride_charge_paise"] = pd.array([to_paise(v) for v in df_raw["ride_charge"]], dtype="Int64")
    df["misc_charge_paise"] = pd.array([to_paise(v) for v in df_raw["misc_charge"]], dtype="Int64")
    df["total_fare_paise"] = pd.array([to_paise(v) for v in df_raw["total_fare"]], dtype="Int64")

    # Standard float INR columns derived cleanly from exact paise (2dp exact)
    df["ride_charge"] = df["ride_charge_paise"].astype("Float64") / 100.0
    df["misc_charge"] = df["misc_charge_paise"].astype("Float64") / 100.0
    df["total_fare"] = df["total_fare_paise"].astype("Float64") / 100.0

    # Numeric trip telemetry
    df["duration"] = pd.to_numeric(df_raw["duration"], errors="raise").astype("int64")
    df["distance"] = pd.to_numeric(df_raw["distance"], errors="raise").astype("float64")

    # Status & service classification
    df["is_completed"] = df["ride_status"] == "completed"
    df["is_cancelled"] = df["ride_status"] == "cancelled"
    df["service_line"] = np.where(
        df["services"].isin(LOGISTICS_SERVICES),
        "Parcel Logistics",
        "Passenger Mobility",
    )
    df["is_parcel_service"] = df["services"].isin(LOGISTICS_SERVICES)

    # Payment normalization (non-destructive: keeps raw payment_method alongside cleaned column)
    df["payment_method_clean"] = np.where(
        df["payment_method_is_literal_nan"] | (df_raw["payment_method"].str.strip() == ""),
        PAYMENT_NOT_APPLICABLE_LABEL,
        df_raw["payment_method"].str.strip(),
    )

    # Temporal parsing
    ride_dt = pd.to_datetime(df_raw["date"], format="%Y-%m-%d", errors="raise")
    combined_ts = pd.to_datetime(
        df_raw["date"] + " " + df_raw["time"],
        format="mixed",
        errors="raise",
    )
    df["ride_date"] = ride_dt
    df["year_month"] = ride_dt.dt.strftime("%Y-%m")
    df["is_complete_calendar_month"] = df["year_month"].isin(COMPLETE_CALENDAR_MONTHS)
    df["month_completeness_label"] = np.where(
        df["is_complete_calendar_month"],
        "Complete Month",
        "Partial Month",
    )
    df["day_of_week"] = ride_dt.dt.day_name()
    df["day_of_week_num"] = ride_dt.dt.dayofweek  # 0=Mon..6=Sun
    df["is_weekend"] = df["day_of_week_num"] >= 5
    df["hour_24"] = combined_ts.dt.hour.astype("int64")
    df["day_part"] = df["hour_24"].map(_hour_to_day_part)
    df["time_clean"] = combined_ts.dt.strftime("%H:%M:%S")
    df["time_microsecond_suffix"] = df_raw["time"].str.extract(r"\.(\d+)$")[0]

    # Derived base localities (clearly labeled as derived; never fabricates coordinates)
    src_parsed = [parse_derived_location(v) for v in df_raw["source"]]
    dst_parsed = [parse_derived_location(v) for v in df_raw["destination"]]
    df["source_base_locality"] = [p[0] for p in src_parsed]
    df["source_suffix"] = [p[1] for p in src_parsed]
    df["destination_base_locality"] = [p[0] for p in dst_parsed]
    df["destination_suffix"] = [p[1] for p in dst_parsed]
    df["base_od_corridor"] = df["source_base_locality"] + " -> " + df["destination_base_locality"]
    df["is_synthetic_suffix_source"] = df["source_suffix"].isin(FICTIONAL_NON_BANGALORE_SUFFIXES)
    df["is_synthetic_suffix_destination"] = df["destination_suffix"].isin(
        FICTIONAL_NON_BANGALORE_SUFFIXES
    )

    # Operational ratios & non-destructive quality flags
    df["implied_speed_kmh"] = df["distance"] / (df["duration"] / 60.0)
    df["fare_per_km"] = np.where(
        df["is_completed"] & (df["distance"] > 0),
        df["total_fare"].astype("float64") / df["distance"],
        np.nan,
    )
    df["fare_per_min"] = np.where(
        df["is_completed"] & (df["duration"] > 0),
        df["total_fare"].astype("float64") / df["duration"],
        np.nan,
    )

    df["is_speed_gt_60_kmh"] = df["implied_speed_kmh"] > SPEED_HIGH_KMH
    df["is_speed_gt_100_kmh"] = df["implied_speed_kmh"] > SPEED_EXTREME_KMH
    df["is_speed_lt_3_kmh"] = df["implied_speed_kmh"] < SPEED_LOW_KMH
    df["is_speed_implausible"] = df["is_speed_gt_60_kmh"] | df["is_speed_lt_3_kmh"]
    df["is_self_loop_raw"] = df_raw["source"] == df_raw["destination"]
    df["is_self_loop_base_locality"] = (
        df["source_base_locality"] == df["destination_base_locality"]
    )
    df["is_cancelled_with_telemetry"] = (
        df["is_cancelled"] & df["distance"].notna() & df["duration"].notna()
    )
    completed_reconciled = (
        (df["ride_charge_paise"] + df["misc_charge_paise"]) == df["total_fare_paise"]
    ).fillna(False).astype(bool)
    cancelled_reconciled = (
        df["ride_charge_paise"].isna()
        & df["misc_charge_paise"].isna()
        & df["total_fare_paise"].isna()
    ).astype(bool)
    df["is_fare_reconciled"] = np.where(
        df["is_completed"],
        completed_reconciled,
        cancelled_reconciled,
    ).astype(bool)
    df["is_fare_per_km_extreme"] = np.where(
        df["is_completed"],
        (df["fare_per_km"] > FARE_PER_KM_HIGH) | (df["fare_per_km"] < FARE_PER_KM_LOW),
        False,
    ).astype(bool)

    return df
