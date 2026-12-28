"""Business KPI computation across all 7 Phase 1 domains with exact integer-paise financial math."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from rapidopulse.eda.config import (
    ABSENT_REAL_WORLD_PAYMENT_METHODS,
    DAY_PART_ORDER,
    DOW_ORDER,
    OBSERVED_PAYMENT_METHODS,
    PAYMENT_NOT_APPLICABLE_LABEL,
    SERVICE_ORDER,
    paise_to_float,
)


def _sum_paise(series: pd.Series) -> int:
    valid = series.dropna()
    return int(valid.sum()) if len(valid) else 0


def _dist_stats(series: pd.Series, decimals: int = 2) -> dict[str, float]:
    s = series.dropna().astype(float)
    if len(s) == 0:
        return {}
    return {
        "min": round(float(s.min()), decimals),
        "p05": round(float(np.percentile(s, 5)), decimals),
        "p25": round(float(np.percentile(s, 25)), decimals),
        "median": round(float(np.percentile(s, 50)), decimals),
        "mean": round(float(s.mean()), decimals),
        "std": round(float(s.std(ddof=1)), decimals),
        "p75": round(float(np.percentile(s, 75)), decimals),
        "p95": round(float(np.percentile(s, 95)), decimals),
        "max": round(float(s.max()), decimals),
    }


def compute_executive_overview(df: pd.DataFrame) -> dict[str, Any]:
    """Executive KPIs using integer paise for exact financial precision."""
    total_bookings = int(len(df))
    completed = df[df["is_completed"]]
    cancelled = df[df["is_cancelled"]]

    completed_bookings = int(len(completed))
    cancelled_bookings = int(len(cancelled))

    all_total_fare_paise = _sum_paise(df["total_fare_paise"])
    completed_fare_paise = _sum_paise(completed["total_fare_paise"])
    cancelled_fare_paise = _sum_paise(cancelled["total_fare_paise"])
    completed_ride_charge_paise = _sum_paise(completed["ride_charge_paise"])
    completed_misc_charge_paise = _sum_paise(completed["misc_charge_paise"])

    passenger_comp = completed[completed["service_line"] == "Passenger Mobility"]
    parcel_comp = completed[completed["service_line"] == "Parcel Logistics"]

    return {
        "grain": "1 row = 1 ride/parcel booking event (all 50,000 rows retained)",
        "currency_label": "Assumed INR (Gross Completed Booking Value — NOT Rapido Net Revenue)",
        "date_range": {
            "earliest_date": df["ride_date"].min().strftime("%Y-%m-%d"),
            "latest_date": df["ride_date"].max().strftime("%Y-%m-%d"),
            "distinct_dates": int(df["ride_date"].nunique()),
        },
        "total_bookings": total_bookings,
        "completed_bookings": completed_bookings,
        "cancelled_bookings": cancelled_bookings,
        "completion_rate_pct": round(100.0 * completed_bookings / total_bookings, 4),
        "cancellation_rate_pct": round(100.0 * cancelled_bookings / total_bookings, 4),
        "total_recorded_fare_all_bookings_paise": all_total_fare_paise,
        "total_recorded_fare_all_bookings_inr": paise_to_float(all_total_fare_paise),
        "completed_gross_fare_value_paise": completed_fare_paise,
        "completed_gross_fare_value_inr": paise_to_float(completed_fare_paise),
        "cancelled_booking_fare_paise": cancelled_fare_paise,
        "cancelled_booking_fare_inr": paise_to_float(cancelled_fare_paise),
        "completed_base_ride_charge_paise": completed_ride_charge_paise,
        "completed_base_ride_charge_inr": paise_to_float(completed_ride_charge_paise),
        "completed_misc_charge_paise": completed_misc_charge_paise,
        "completed_misc_charge_inr": paise_to_float(completed_misc_charge_paise),
        "avg_completed_fare_inr": round(paise_to_float(completed_fare_paise) / completed_bookings, 2),
        "median_completed_fare_inr": round(float(completed["total_fare"].median()), 2),
        "completed_avg_distance_km": round(float(completed["distance"].mean()), 2),
        "completed_avg_duration_min": round(float(completed["duration"].mean()), 2),
        "passenger_mobility_completed_bookings": int(len(passenger_comp)),
        "passenger_mobility_gross_fare_inr": paise_to_float(_sum_paise(passenger_comp["total_fare_paise"])),
        "parcel_logistics_completed_bookings": int(len(parcel_comp)),
        "parcel_logistics_gross_fare_inr": paise_to_float(_sum_paise(parcel_comp["total_fare_paise"])),
    }


def compute_service_performance(df: pd.DataFrame) -> dict[str, Any]:
    """Service-level performance plus Passenger Mobility vs Parcel Logistics rollup."""
    total_bookings = len(df)
    total_gross_paise = _sum_paise(df.loc[df["is_completed"], "total_fare_paise"])

    by_service: list[dict[str, Any]] = []
    for svc in SERVICE_ORDER:
        sub = df[df["services"] == svc]
        comp = sub[sub["is_completed"]]
        canc = sub[sub["is_cancelled"]]
        gross_p = _sum_paise(comp["total_fare_paise"])
        base_p = _sum_paise(comp["ride_charge_paise"])
        misc_p = _sum_paise(comp["misc_charge_paise"])

        by_service.append(
            {
                "service": svc,
                "service_line": "Parcel Logistics" if svc == "parcel" else "Passenger Mobility",
                "total_bookings": int(len(sub)),
                "booking_share_pct": round(100.0 * len(sub) / total_bookings, 2),
                "completed_bookings": int(len(comp)),
                "cancelled_bookings": int(len(canc)),
                "completion_rate_pct": round(100.0 * len(comp) / len(sub), 2),
                "cancellation_rate_pct": round(100.0 * len(canc) / len(sub), 2),
                "base_ride_charge_inr": paise_to_float(base_p),
                "misc_charge_inr": paise_to_float(misc_p),
                "completed_gross_fare_inr": paise_to_float(gross_p),
                "completed_gross_fare_paise": gross_p,
                "gross_fare_share_pct": round(100.0 * gross_p / total_gross_paise, 2),
                "avg_completed_fare_inr": round(paise_to_float(gross_p) / len(comp), 2),
                "median_completed_fare_inr": round(float(comp["total_fare"].median()), 2),
                "std_completed_fare_inr": round(float(comp["total_fare"].std(ddof=1)), 2),
                "p25_completed_fare_inr": round(float(np.percentile(comp["total_fare"].astype(float), 25)), 2),
                "p75_completed_fare_inr": round(float(np.percentile(comp["total_fare"].astype(float), 75)), 2),
                "avg_completed_distance_km": round(float(comp["distance"].mean()), 2),
                "median_completed_distance_km": round(float(comp["distance"].median()), 2),
                "avg_completed_duration_min": round(float(comp["duration"].mean()), 2),
                "median_completed_duration_min": round(float(comp["duration"].median()), 2),
                "speed_gt_60_kmh_pct_all": round(100.0 * float(sub["is_speed_gt_60_kmh"].mean()), 2),
            }
        )

    by_service_line: list[dict[str, Any]] = []
    for line in ("Passenger Mobility", "Parcel Logistics"):
        sub = df[df["service_line"] == line]
        comp = sub[sub["is_completed"]]
        canc = sub[sub["is_cancelled"]]
        gross_p = _sum_paise(comp["total_fare_paise"])
        by_service_line.append(
            {
                "service_line": line,
                "total_bookings": int(len(sub)),
                "booking_share_pct": round(100.0 * len(sub) / total_bookings, 2),
                "completed_bookings": int(len(comp)),
                "cancelled_bookings": int(len(canc)),
                "completion_rate_pct": round(100.0 * len(comp) / len(sub), 2),
                "cancellation_rate_pct": round(100.0 * len(canc) / len(sub), 2),
                "completed_gross_fare_inr": paise_to_float(gross_p),
                "completed_gross_fare_paise": gross_p,
                "gross_fare_share_pct": round(100.0 * gross_p / total_gross_paise, 2),
                "avg_completed_fare_inr": round(paise_to_float(gross_p) / len(comp), 2),
                "median_completed_fare_inr": round(float(comp["total_fare"].median()), 2),
                "avg_completed_distance_km": round(float(comp["distance"].mean()), 2),
                "avg_completed_duration_min": round(float(comp["duration"].mean()), 2),
            }
        )

    return {"by_service": by_service, "by_service_line": by_service_line}


def compute_fare_analysis(df: pd.DataFrame) -> dict[str, Any]:
    """Fare breakdown, buckets, outliers, and exact 3-way paise reconciliation."""
    comp = df[df["is_completed"]]
    canc = df[df["is_cancelled"]]

    base_p = _sum_paise(comp["ride_charge_paise"])
    misc_p = _sum_paise(comp["misc_charge_paise"])
    comp_tot_p = _sum_paise(comp["total_fare_paise"])
    all_tot_p = _sum_paise(df["total_fare_paise"])
    canc_tot_p = _sum_paise(canc["total_fare_paise"])

    # Fare band distribution (completed rides)
    bins = [0, 200, 400, 600, 800, 1100]
    labels = ["50 - 200", "200.01 - 400", "400.01 - 600", "600.01 - 800", "800.01 - 1,050"]
    bands = pd.cut(comp["total_fare"].astype(float), bins=bins, labels=labels, include_lowest=True)
    fare_bands: list[dict[str, Any]] = []
    for lbl in labels:
        mask = bands == lbl
        sub = comp[mask]
        sub_p = _sum_paise(sub["total_fare_paise"])
        fare_bands.append(
            {
                "fare_band_inr": lbl,
                "completed_bookings": int(len(sub)),
                "booking_share_pct": round(100.0 * len(sub) / len(comp), 2),
                "gross_fare_inr": paise_to_float(sub_p),
                "gross_fare_share_pct": round(100.0 * sub_p / comp_tot_p, 2),
                "avg_fare_inr": round(paise_to_float(sub_p) / len(sub), 2) if len(sub) else 0.0,
            }
        )

    # Fare-per-km band distribution (reveals ratio outliers)
    fpk = comp["fare_per_km"].astype(float)
    fpk_bins = [0, 5, 15, 30, 60, 100, 10000]
    fpk_labels = ["<= 5 /km", "5 - 15 /km", "15 - 30 /km", "30 - 60 /km", "60 - 100 /km", "> 100 /km"]
    fpk_cut = pd.cut(fpk, bins=fpk_bins, labels=fpk_labels, right=True)
    fare_per_km_bands = [
        {
            "fare_per_km_band": lbl,
            "completed_bookings": int((fpk_cut == lbl).sum()),
            "share_pct": round(100.0 * int((fpk_cut == lbl).sum()) / len(comp), 2),
        }
        for lbl in fpk_labels
    ]

    # IQR outlier counts for fare & fare_per_km
    def _iqr_counts(s: pd.Series) -> dict[str, Any]:
        vals = s.dropna().astype(float)
        q1, q3 = float(np.percentile(vals, 25)), float(np.percentile(vals, 75))
        iqr = q3 - q1
        lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        return {
            "q1": round(q1, 2),
            "q3": round(q3, 2),
            "iqr": round(iqr, 2),
            "lower_fence": round(lo, 2),
            "upper_fence": round(hi, 2),
            "iqr_1_5_outlier_count": int(((vals < lo) | (vals > hi)).sum()),
            "iqr_1_5_outlier_pct": round(100.0 * int(((vals < lo) | (vals > hi)).sum()) / len(vals), 2),
        }

    reconciliation = {
        "component_sum_paise": base_p + misc_p,
        "completed_total_fare_paise": comp_tot_p,
        "component_vs_total_diff_paise": abs((base_p + misc_p) - comp_tot_p),
        "component_reconciles_exact": (base_p + misc_p) == comp_tot_p,
        "all_bookings_total_fare_paise": all_tot_p,
        "cancelled_total_fare_paise": canc_tot_p,
        "all_vs_completed_diff_paise": abs(all_tot_p - comp_tot_p),
        "all_vs_completed_reconciles_exact": (all_tot_p == comp_tot_p) and (canc_tot_p == 0),
        "row_level_reconciled_count": int(df["is_fare_reconciled"].sum()),
        "row_level_unreconciled_count": int((~df["is_fare_reconciled"]).sum()),
        "raw_float_drift_rows": int(df["total_fare_has_float_drift"].sum()),
    }

    return {
        "summary": {
            "base_ride_charge_inr": paise_to_float(base_p),
            "base_ride_charge_share_pct": round(100.0 * base_p / comp_tot_p, 2),
            "misc_charge_inr": paise_to_float(misc_p),
            "misc_charge_share_pct": round(100.0 * misc_p / comp_tot_p, 2),
            "total_recorded_fare_all_inr": paise_to_float(all_tot_p),
            "completed_gross_fare_inr": paise_to_float(comp_tot_p),
            "cancelled_booking_fare_inr": paise_to_float(canc_tot_p),
            "avg_completed_fare_inr": round(paise_to_float(comp_tot_p) / len(comp), 2),
            "median_completed_fare_inr": round(float(comp["total_fare"].median()), 2),
            "misc_charge_zero_count": int((comp["misc_charge_paise"] == 0).sum()),
            "revenue_governance_note": "Gross Completed Booking Value (Assumed INR); NOT Rapido Net Revenue.",
        },
        "distributions": {
            "ride_charge": _dist_stats(comp["ride_charge"]),
            "misc_charge": _dist_stats(comp["misc_charge"]),
            "total_fare": _dist_stats(comp["total_fare"]),
            "fare_per_km": _dist_stats(fpk),
            "fare_per_min": _dist_stats(comp["fare_per_min"]),
        },
        "outliers": {
            "total_fare_iqr": _iqr_counts(comp["total_fare"]),
            "ride_charge_iqr": _iqr_counts(comp["ride_charge"]),
            "misc_charge_iqr": _iqr_counts(comp["misc_charge"]),
            "fare_per_km_iqr": _iqr_counts(fpk),
            "fare_per_km_gt_100_count": int((fpk > 100.0).sum()),
            "fare_per_km_lt_5_count": int((fpk < 5.0).sum()),
        },
        "fare_bands": fare_bands,
        "fare_per_km_bands": fare_per_km_bands,
        "reconciliation": reconciliation,
    }


def compute_temporal_analysis(df: pd.DataFrame) -> dict[str, Any]:
    """Daily, monthly (partial vs complete), hourly, normalized DOW, and service-time matrices."""
    # 1. Monthly table with explicit partial vs complete labeling
    monthly_rows: list[dict[str, Any]] = []
    for ym, grp in df.groupby("year_month", sort=True):
        comp = grp[grp["is_completed"]]
        obs_days = int(grp["ride_date"].nunique())
        cal_days = int(pd.Period(ym, freq="M").days_in_month)
        gross_p = _sum_paise(comp["total_fare_paise"])
        monthly_rows.append(
            {
                "year_month": str(ym),
                "month_status": "Complete Month" if obs_days == cal_days else "Partial Month",
                "first_date": grp["ride_date"].min().strftime("%Y-%m-%d"),
                "last_date": grp["ride_date"].max().strftime("%Y-%m-%d"),
                "observed_days": obs_days,
                "calendar_days": cal_days,
                "coverage_pct": round(100.0 * obs_days / cal_days, 2),
                "total_bookings": int(len(grp)),
                "completed_bookings": int(len(comp)),
                "cancelled_bookings": int(len(grp) - len(comp)),
                "cancellation_rate_pct": round(100.0 * (len(grp) - len(comp)) / len(grp), 2),
                "avg_bookings_per_active_day": round(len(grp) / obs_days, 2),
                "completed_gross_fare_inr": paise_to_float(gross_p),
                "avg_gross_fare_per_active_day_inr": round(paise_to_float(gross_p) / obs_days, 2),
            }
        )

    # 2. Daily bookings
    daily_rows: list[dict[str, Any]] = []
    for dt_val, grp in df.groupby("ride_date", sort=True):
        comp = grp[grp["is_completed"]]
        gross_p = _sum_paise(comp["total_fare_paise"])
        daily_rows.append(
            {
                "date": dt_val.strftime("%Y-%m-%d"),
                "year_month": dt_val.strftime("%Y-%m"),
                "day_of_week": dt_val.day_name(),
                "is_weekend": bool(dt_val.dayofweek >= 5),
                "month_status": str(grp["month_completeness_label"].iloc[0]),
                "total_bookings": int(len(grp)),
                "completed_bookings": int(len(comp)),
                "cancelled_bookings": int(len(grp) - len(comp)),
                "cancellation_rate_pct": round(100.0 * (len(grp) - len(comp)) / len(grp), 2),
                "completed_gross_fare_inr": paise_to_float(gross_p),
            }
        )

    # 3. Hourly distribution (overall + by service)
    hourly_rows: list[dict[str, Any]] = []
    for hr in range(24):
        grp = df[df["hour_24"] == hr]
        comp = grp[grp["is_completed"]]
        gross_p = _sum_paise(comp["total_fare_paise"])
        row = {
            "hour_24": hr,
            "hour_label": f"{hr:02d}:00",
            "day_part": str(grp["day_part"].iloc[0]),
            "total_bookings": int(len(grp)),
            "booking_share_pct": round(100.0 * len(grp) / len(df), 2),
            "completed_bookings": int(len(comp)),
            "cancelled_bookings": int(len(grp) - len(comp)),
            "cancellation_rate_pct": round(100.0 * (len(grp) - len(comp)) / len(grp), 2),
            "completed_gross_fare_inr": paise_to_float(gross_p),
        }
        for svc in SERVICE_ORDER:
            row[f"svc_{svc.replace(' ', '_')}"] = int((grp["services"] == svc).sum())
        hourly_rows.append(row)

    # 4. Day-of-week normalized for calendar occurrences
    dow_rows: list[dict[str, Any]] = []
    for dow in DOW_ORDER:
        grp = df[df["day_of_week"] == dow]
        comp = grp[grp["is_completed"]]
        n_occ = int(grp["ride_date"].nunique())
        gross_p = _sum_paise(comp["total_fare_paise"])
        dow_rows.append(
            {
                "day_of_week": dow,
                "day_type": "Weekend" if dow in {"Saturday", "Sunday"} else "Weekday",
                "calendar_occurrences": n_occ,
                "total_bookings": int(len(grp)),
                "raw_share_pct": round(100.0 * len(grp) / len(df), 2),
                "avg_bookings_per_occurrence": round(len(grp) / n_occ, 2),
                "completed_bookings": int(len(comp)),
                "cancellation_rate_pct": round(100.0 * (len(grp) - len(comp)) / len(grp), 2),
                "completed_gross_fare_inr": paise_to_float(gross_p),
                "avg_gross_fare_per_occurrence_inr": round(paise_to_float(gross_p) / n_occ, 2),
            }
        )

    # 5. Normalized Weekday vs Weekend summary
    wd_grp = df[~df["is_weekend"]]
    we_grp = df[df["is_weekend"]]
    wd_days = int(wd_grp["ride_date"].nunique())
    we_days = int(we_grp["ride_date"].nunique())
    wd_comp = wd_grp[wd_grp["is_completed"]]
    we_comp = we_grp[we_grp["is_completed"]]
    weekday_vs_weekend = [
        {
            "day_type": "Weekday (Mon-Fri)",
            "calendar_days": wd_days,
            "total_bookings": int(len(wd_grp)),
            "avg_bookings_per_day": round(len(wd_grp) / wd_days, 2),
            "completed_bookings": int(len(wd_comp)),
            "cancellation_rate_pct": round(100.0 * (len(wd_grp) - len(wd_comp)) / len(wd_grp), 2),
            "completed_gross_fare_inr": paise_to_float(_sum_paise(wd_comp["total_fare_paise"])),
            "avg_gross_fare_per_day_inr": round(paise_to_float(_sum_paise(wd_comp["total_fare_paise"])) / wd_days, 2),
        },
        {
            "day_type": "Weekend (Sat-Sun)",
            "calendar_days": we_days,
            "total_bookings": int(len(we_grp)),
            "avg_bookings_per_day": round(len(we_grp) / we_days, 2),
            "completed_bookings": int(len(we_comp)),
            "cancellation_rate_pct": round(100.0 * (len(we_grp) - len(we_comp)) / len(we_grp), 2),
            "completed_gross_fare_inr": paise_to_float(_sum_paise(we_comp["total_fare_paise"])),
            "avg_gross_fare_per_day_inr": round(paise_to_float(_sum_paise(we_comp["total_fare_paise"])) / we_days, 2),
        },
    ]

    # 6. Service-specific day-part matrix
    service_daypart_rows: list[dict[str, Any]] = []
    for svc in SERVICE_ORDER:
        sub = df[df["services"] == svc]
        row: dict[str, Any] = {"service": svc, "total_bookings": int(len(sub))}
        for dp in DAY_PART_ORDER:
            cnt = int((sub["day_part"] == dp).sum())
            row[dp] = cnt
            row[f"{dp}_pct"] = round(100.0 * cnt / len(sub), 2)
        service_daypart_rows.append(row)

    return {
        "monthly": monthly_rows,
        "daily": daily_rows,
        "hourly": hourly_rows,
        "day_of_week": dow_rows,
        "weekday_vs_weekend": weekday_vs_weekend,
        "service_by_day_part": service_daypart_rows,
    }


def compute_location_analysis(df: pd.DataFrame) -> dict[str, Any]:
    """Derived base Bangalore locality counts, top OD corridors, and service-by-locality breakdown."""
    # Pickup derived base localities (all 152)
    pickup_agg = (
        df.groupby("source_base_locality", sort=False)
        .agg(
            pickup_bookings=("ride_id", "count"),
            completed_pickups=("is_completed", "sum"),
            cancelled_pickups=("is_cancelled", "sum"),
            completed_gross_fare_paise=("total_fare_paise", lambda s: int(s.dropna().sum())),
            avg_distance_km=("distance", "mean"),
        )
        .reset_index()
        .rename(columns={"source_base_locality": "derived_base_locality"})
    )
    pickup_agg["completed_gross_fare_inr"] = pickup_agg["completed_gross_fare_paise"].map(paise_to_float)
    pickup_agg["cancellation_rate_pct"] = (
        100.0 * pickup_agg["cancelled_pickups"] / pickup_agg["pickup_bookings"]
    ).round(2)
    pickup_agg["avg_distance_km"] = pickup_agg["avg_distance_km"].round(2)
    pickup_agg = pickup_agg.sort_values(
        ["pickup_bookings", "derived_base_locality"], ascending=[False, True]
    ).reset_index(drop=True)

    # Destination derived base localities (all 152)
    drop_agg = (
        df.groupby("destination_base_locality", sort=False)
        .agg(
            drop_bookings=("ride_id", "count"),
            completed_drops=("is_completed", "sum"),
            cancelled_drops=("is_cancelled", "sum"),
            completed_gross_fare_paise=("total_fare_paise", lambda s: int(s.dropna().sum())),
        )
        .reset_index()
        .rename(columns={"destination_base_locality": "derived_base_locality"})
    )
    drop_agg["completed_gross_fare_inr"] = drop_agg["completed_gross_fare_paise"].map(paise_to_float)
    drop_agg["cancellation_rate_pct"] = (
        100.0 * drop_agg["cancelled_drops"] / drop_agg["drop_bookings"]
    ).round(2)
    drop_agg = drop_agg.sort_values(
        ["drop_bookings", "derived_base_locality"], ascending=[False, True]
    ).reset_index(drop=True)

    # Combined locality summary (top 25 by total pickup+drop touchpoints)
    combined = pd.merge(
        pickup_agg[["derived_base_locality", "pickup_bookings", "completed_gross_fare_inr", "cancellation_rate_pct"]],
        drop_agg[["derived_base_locality", "drop_bookings"]],
        on="derived_base_locality",
        how="outer",
    )
    combined["total_touchpoints"] = combined["pickup_bookings"] + combined["drop_bookings"]
    combined["net_pickup_minus_drop"] = combined["pickup_bookings"] - combined["drop_bookings"]
    combined = combined.sort_values(
        ["total_touchpoints", "derived_base_locality"], ascending=[False, True]
    ).reset_index(drop=True)

    # Top derived base OD corridors
    od_agg = (
        df.groupby(["source_base_locality", "destination_base_locality", "base_od_corridor"], sort=False)
        .agg(
            bookings=("ride_id", "count"),
            completed_bookings=("is_completed", "sum"),
            avg_distance_km=("distance", "mean"),
            min_distance_km=("distance", "min"),
            max_distance_km=("distance", "max"),
            completed_gross_fare_paise=("total_fare_paise", lambda s: int(s.dropna().sum())),
        )
        .reset_index()
    )
    od_agg["avg_distance_km"] = od_agg["avg_distance_km"].round(2)
    od_agg["distance_range_km"] = (od_agg["max_distance_km"] - od_agg["min_distance_km"]).round(2)
    od_agg["completed_gross_fare_inr"] = od_agg["completed_gross_fare_paise"].map(paise_to_float)
    od_agg = od_agg.sort_values(["bookings", "base_od_corridor"], ascending=[False, True]).reset_index(drop=True)

    # Service distribution across top 15 pickup base localities
    top15_locs = pickup_agg["derived_base_locality"].head(15).tolist()
    svc_loc_rows: list[dict[str, Any]] = []
    for loc in top15_locs:
        sub = df[df["source_base_locality"] == loc]
        row: dict[str, Any] = {"derived_base_locality": loc, "total_pickups": int(len(sub))}
        for svc in SERVICE_ORDER:
            row[svc] = int((sub["services"] == svc).sum())
        svc_loc_rows.append(row)

    return {
        "governance_note": (
            "Localities are derived by deterministically stripping synthetic suffixes from raw "
            "source/destination strings (152 base Bangalore localities x 88 suffixes). No GPS "
            "coordinates exist and none were fabricated."
        ),
        "summary": {
            "raw_distinct_pickup_strings": int(df["source"].nunique()),
            "raw_distinct_drop_strings": int(df["destination"].nunique()),
            "raw_distinct_od_routes": int((df["source"] + " -> " + df["destination"]).nunique()),
            "derived_distinct_base_pickup_localities": int(df["source_base_locality"].nunique()),
            "derived_distinct_base_drop_localities": int(df["destination_base_locality"].nunique()),
            "derived_distinct_base_od_corridors": int(df["base_od_corridor"].nunique()),
            "distinct_suffixes": int(pd.concat([df["source_suffix"], df["destination_suffix"]]).nunique()),
            "rows_with_fictional_non_bangalore_pickup_suffix": int(df["is_synthetic_suffix_source"].sum()),
            "rows_with_fictional_non_bangalore_drop_suffix": int(df["is_synthetic_suffix_destination"].sum()),
            "raw_self_loop_count": int(df["is_self_loop_raw"].sum()),
            "base_locality_self_loop_count": int(df["is_self_loop_base_locality"].sum()),
            "pickup_base_locality_min_count": int(pickup_agg["pickup_bookings"].min()),
            "pickup_base_locality_mean_count": round(float(pickup_agg["pickup_bookings"].mean()), 2),
            "pickup_base_locality_max_count": int(pickup_agg["pickup_bookings"].max()),
        },
        "top_pickup_base_localities": pickup_agg.drop(columns=["completed_gross_fare_paise"]).head(25).to_dict(orient="records"),
        "top_drop_base_localities": drop_agg.drop(columns=["completed_gross_fare_paise"]).head(25).to_dict(orient="records"),
        "top_combined_base_localities": combined.head(25).to_dict(orient="records"),
        "top_base_od_corridors": od_agg.drop(columns=["completed_gross_fare_paise"]).head(25).to_dict(orient="records"),
        "service_by_top15_pickup_locality": svc_loc_rows,
        "all_pickup_base_localities_df": pickup_agg.drop(columns=["completed_gross_fare_paise"]),
    }


def compute_operational_analysis(df: pd.DataFrame) -> dict[str, Any]:
    """Completed distance/duration, implied speed monitoring, self-loops, and cancelled telemetry."""
    comp = df[df["is_completed"]]
    canc = df[df["is_cancelled"]]

    # Speed bands across all rides and completed rides
    speed_bins = [0, 3, 20, 40, 60, 80, 100, 1000]
    speed_labels = [
        "< 3 km/h (Crawl Anomaly)",
        "3 - 20 km/h (Congested Urban)",
        "20 - 40 km/h (Normal Urban)",
        "40 - 60 km/h (Fast Arterial)",
        "60 - 80 km/h (Implausible Urban)",
        "80 - 100 km/h (Severe Anomaly)",
        "> 100 km/h (Physically Impossible)",
    ]
    all_cut = pd.cut(df["implied_speed_kmh"], bins=speed_bins, labels=speed_labels, right=True)
    comp_cut = pd.cut(comp["implied_speed_kmh"], bins=speed_bins, labels=speed_labels, right=True)

    speed_bands = []
    for lbl in speed_labels:
        all_cnt = int((all_cut == lbl).sum())
        comp_cnt = int((comp_cut == lbl).sum())
        speed_bands.append(
            {
                "speed_band": lbl,
                "all_bookings": all_cnt,
                "all_share_pct": round(100.0 * all_cnt / len(df), 2),
                "completed_bookings": comp_cnt,
                "completed_share_pct": round(100.0 * comp_cnt / len(comp), 2),
                "is_anomaly_band": lbl.startswith("< 3") or lbl.startswith("60") or lbl.startswith("80") or lbl.startswith("> 100"),
            }
        )

    # Speed anomaly rates by service (completed vs all)
    speed_by_service = []
    for svc in SERVICE_ORDER:
        sub_all = df[df["services"] == svc]
        sub_comp = comp[comp["services"] == svc]
        speed_by_service.append(
            {
                "service": svc,
                "completed_bookings": int(len(sub_comp)),
                "completed_median_speed_kmh": round(float(sub_comp["implied_speed_kmh"].median()), 2),
                "completed_mean_speed_kmh": round(float(sub_comp["implied_speed_kmh"].mean()), 2),
                "completed_max_speed_kmh": round(float(sub_comp["implied_speed_kmh"].max()), 2),
                "completed_gt_60_count": int(sub_comp["is_speed_gt_60_kmh"].sum()),
                "completed_gt_60_pct": round(100.0 * float(sub_comp["is_speed_gt_60_kmh"].mean()), 2),
                "completed_gt_100_count": int(sub_comp["is_speed_gt_100_kmh"].sum()),
                "completed_lt_3_count": int(sub_comp["is_speed_lt_3_kmh"].sum()),
                "all_gt_60_count": int(sub_all["is_speed_gt_60_kmh"].sum()),
                "all_gt_60_pct": round(100.0 * float(sub_all["is_speed_gt_60_kmh"].mean()), 2),
            }
        )

    # Self-loop audit
    raw_loops = df[df["is_self_loop_raw"]][
        ["ride_id", "date", "services", "ride_status", "source", "distance", "duration", "total_fare"]
    ].copy()
    raw_loops["total_fare"] = raw_loops["total_fare"].astype(object).where(raw_loops["total_fare"].notna(), None)

    return {
        "completed_distance_stats": _dist_stats(comp["distance"]),
        "cancelled_distance_stats": _dist_stats(canc["distance"]),
        "completed_duration_stats": _dist_stats(comp["duration"]),
        "cancelled_duration_stats": _dist_stats(canc["duration"]),
        "completed_speed_stats_kmh": _dist_stats(comp["implied_speed_kmh"]),
        "all_speed_stats_kmh": _dist_stats(df["implied_speed_kmh"]),
        "speed_bands": speed_bands,
        "speed_by_service": speed_by_service,
        "anomaly_counts": {
            "completed_speed_gt_60_kmh": int(comp["is_speed_gt_60_kmh"].sum()),
            "completed_speed_gt_60_pct": round(100.0 * float(comp["is_speed_gt_60_kmh"].mean()), 2),
            "completed_speed_gt_100_kmh": int(comp["is_speed_gt_100_kmh"].sum()),
            "completed_speed_lt_3_kmh": int(comp["is_speed_lt_3_kmh"].sum()),
            "completed_speed_implausible_total": int(comp["is_speed_implausible"].sum()),
            "all_speed_gt_60_kmh": int(df["is_speed_gt_60_kmh"].sum()),
            "all_speed_gt_60_pct": round(100.0 * float(df["is_speed_gt_60_kmh"].mean()), 2),
            "all_speed_implausible_total": int(df["is_speed_implausible"].sum()),
            "all_speed_implausible_pct": round(100.0 * float(df["is_speed_implausible"].mean()), 2),
            "raw_self_loops": int(df["is_self_loop_raw"].sum()),
            "base_locality_self_loops": int(df["is_self_loop_base_locality"].sum()),
            "cancelled_with_populated_telemetry": int(df["is_cancelled_with_telemetry"].sum()),
            "cancelled_with_populated_telemetry_pct": round(100.0 * int(df["is_cancelled_with_telemetry"].sum()) / len(canc), 2),
        },
        "raw_self_loop_records": raw_loops.to_dict(orient="records"),
    }


def compute_payment_analysis(df: pd.DataFrame) -> dict[str, Any]:
    """Payment method breakdown, literal-nan missingness, service cross-tab, and absent rails."""
    comp = df[df["is_completed"]]
    total_gross_p = _sum_paise(comp["total_fare_paise"])

    overall_rows: list[dict[str, Any]] = []
    for pm in (*OBSERVED_PAYMENT_METHODS, PAYMENT_NOT_APPLICABLE_LABEL):
        sub = df[df["payment_method_clean"] == pm]
        sub_comp = sub[sub["is_completed"]]
        gross_p = _sum_paise(sub_comp["total_fare_paise"])
        overall_rows.append(
            {
                "payment_method": pm,
                "channel_type": "Not Applicable" if pm == PAYMENT_NOT_APPLICABLE_LABEL else "Digital / UPI-Wallet",
                "total_bookings": int(len(sub)),
                "share_of_all_bookings_pct": round(100.0 * len(sub) / len(df), 2),
                "completed_bookings": int(len(sub_comp)),
                "share_of_completed_pct": round(100.0 * len(sub_comp) / len(comp), 2) if len(sub_comp) else 0.0,
                "completed_gross_fare_inr": paise_to_float(gross_p),
                "gross_fare_share_pct": round(100.0 * gross_p / total_gross_p, 2) if gross_p else 0.0,
                "avg_completed_fare_inr": round(paise_to_float(gross_p) / len(sub_comp), 2) if len(sub_comp) else 0.0,
                "median_completed_fare_inr": round(float(sub_comp["total_fare"].median()), 2) if len(sub_comp) else 0.0,
            }
        )

    # Payment method by service (completed rides)
    by_service_rows: list[dict[str, Any]] = []
    for svc in SERVICE_ORDER:
        sub = comp[comp["services"] == svc]
        row: dict[str, Any] = {"service": svc, "completed_bookings": int(len(sub))}
        for pm in OBSERVED_PAYMENT_METHODS:
            cnt = int((sub["payment_method_clean"] == pm).sum())
            row[pm] = cnt
            row[f"{pm}_pct"] = round(100.0 * cnt / len(sub), 2)
        by_service_rows.append(row)

    absent_channels = [
        {
            "expected_real_world_channel": ch,
            "observed_bookings": 0,
            "status": "Absent in source CSV (not fabricated)",
        }
        for ch in ABSENT_REAL_WORLD_PAYMENT_METHODS
    ]

    return {
        "overall": overall_rows,
        "by_service_completed": by_service_rows,
        "missing_payment_audit": {
            "raw_literal_nan_rows": int(df["payment_method_is_literal_nan"].sum()),
            "completed_missing_payment_rows": int((df["is_completed"] & df["payment_method_is_literal_nan"]).sum()),
            "cancelled_literal_nan_rows": int((df["is_cancelled"] & df["payment_method_is_literal_nan"]).sum()),
            "normalization_rule": f"Raw literal 'nan' mapped to '{PAYMENT_NOT_APPLICABLE_LABEL}' without deleting rows.",
        },
        "absent_real_world_channels": absent_channels,
    }


def compute_data_quality_flags_summary(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Summary register of all non-destructive Phase 1 quality flags."""
    n = len(df)
    comp_n = int(df["is_completed"].sum())
    specs = [
        ("DQ-001", "Critical", "is_synthetic_microsecond_cluster", n, n, "All 50,000 timestamps collapse into 49 Windows ~15.6ms timer ticks."),
        ("DQ-002", "Critical", "fare_distance_decoupling", comp_n, n, "Completed total_fare vs distance r=-0.0047; flat pricing across all 5 services."),
        ("DQ-003", "High", "is_speed_gt_60_kmh", int(df["is_speed_gt_60_kmh"].sum()), n, "Implied average urban speed > 60 km/h (max 299.82 km/h); retained with flag."),
        ("DQ-003b", "High", "is_speed_gt_100_kmh", int(df["is_speed_gt_100_kmh"].sum()), n, "Physically impossible urban average speed > 100 km/h; retained with flag."),
        ("DQ-003c", "Medium", "is_speed_lt_3_kmh", int(df["is_speed_lt_3_kmh"].sum()), n, "Implied average speed < 3 km/h (slower than walking); retained with flag."),
        ("DQ-004", "High", "is_cancelled_with_telemetry", int(df["is_cancelled_with_telemetry"].sum()), n, "100% of cancelled rides carry populated distance (1-50 km) and duration (10-119 min)."),
        ("DQ-005a", "High", "is_synthetic_suffix_source", int(df["is_synthetic_suffix_source"].sum()), n, "Pickup strings use fictional non-Bangalore suffixes (Harbor, Cove, Pier, Quay, Dam, Mews)."),
        ("DQ-005b", "Medium", "is_self_loop_raw", int(df["is_self_loop_raw"].sum()), n, "Exact source == destination trips with 25-47 km distances."),
        ("DQ-005c", "Low", "is_self_loop_base_locality", int(df["is_self_loop_base_locality"].sum()), n, "Intra-locality trips sharing the same derived base Bangalore locality."),
        ("DQ-006", "Medium", "payment_method_is_literal_nan", int(df["payment_method_is_literal_nan"].sum()), n, "Cancelled rows store payment_method as literal string 'nan'; normalized cleanly."),
        ("DQ-007", "Low", "total_fare_has_float_drift", int(df["total_fare_has_float_drift"].sum()), n, "Raw CSV total_fare has >2dp IEEE 754 float drift; normalized via integer paise."),
        ("DQ-008", "High", "is_fare_per_km_extreme", int(df["is_fare_per_km_extreme"].sum()), comp_n, "Completed rides with fare/km > 100 INR (4,164) or < 5 INR (3,050)."),
        ("DQ-009", "Medium", "is_partial_calendar_month", int((~df["is_complete_calendar_month"]).sum()), n, "Rows in partial boundary months 2024-06 (14d) and 2024-08 (16d)."),
    ]
    rows = []
    for fid, sev, flag_col, cnt, denom, desc in specs:
        rows.append(
            {
                "issue_id": fid,
                "severity": sev,
                "quality_flag": flag_col,
                "flagged_rows": cnt,
                "denominator_rows": denom,
                "flagged_pct": round(100.0 * cnt / denom, 2) if denom else 0.0,
                "treatment": "Retained (non-destructive boolean flag)",
                "description": desc,
            }
        )
    return rows


def compute_all_phase1_metrics(df: pd.DataFrame) -> dict[str, Any]:
    """Compute all 7 Phase 1 business analytics domains plus data quality summary."""
    return {
        "executive_overview": compute_executive_overview(df),
        "service_performance": compute_service_performance(df),
        "fare_analysis": compute_fare_analysis(df),
        "temporal_analysis": compute_temporal_analysis(df),
        "location_analysis": compute_location_analysis(df),
        "operational_analysis": compute_operational_analysis(df),
        "payment_analysis": compute_payment_analysis(df),
        "data_quality_flags": compute_data_quality_flags_summary(df),
    }
