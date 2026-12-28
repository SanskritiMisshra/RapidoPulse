"""Financial metric validation: reconciliation, fare-distance plausibility, parcel comparability."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def _spearman_corr(x: pd.Series, y: pd.Series) -> float:
    rx = x.rank(method="average")
    ry = y.rank(method="average")
    return float(np.corrcoef(rx, ry)[0, 1])


def audit_financials(df_typed: pd.DataFrame) -> dict[str, Any]:
    """Audit fare definitions, reconciliation, service economics, and payment distributions."""
    completed = df_typed[df_typed["ride_status"] == "completed"].copy()
    cancelled = df_typed[df_typed["ride_status"] == "cancelled"].copy()

    rc = pd.to_numeric(completed["ride_charge"], errors="coerce")
    mc = pd.to_numeric(completed["misc_charge"], errors="coerce")
    tf = pd.to_numeric(completed["total_fare"], errors="coerce")
    dist = pd.to_numeric(completed["distance"], errors="coerce")
    dur = pd.to_numeric(completed["duration"], errors="coerce")

    # 1. Additive reconciliation: ride_charge + misc_charge vs total_fare
    calc_total = rc + mc
    diff = (tf - calc_total).abs()
    valid_rec = diff.notna()
    exact_zero_matches = int((diff[valid_rec] == 0.0).sum())
    within_1e9_matches = int((diff[valid_rec] <= 1e-9).sum())
    within_001_matches = int((diff[valid_rec] <= 0.01).sum())
    exceeding_001 = int((diff[valid_rec] > 0.01).sum())

    sum_rc = float(rc.sum())
    sum_mc = float(mc.sum())
    sum_tf = float(tf.sum())
    aggregate_diff = abs(sum_tf - (sum_rc + sum_mc))

    reconciliation = {
        "completed_rows_evaluated": int(valid_rec.sum()),
        "exact_float_zero_diff_rows": exact_zero_matches,
        "within_1e9_tolerance_rows": within_1e9_matches,
        "within_0_01_currency_unit_rows": within_001_matches,
        "exceeding_0_01_rows": exceeding_001,
        "max_abs_row_diff": float(diff[valid_rec].max()) if valid_rec.any() else 0.0,
        "sum_ride_charge": round(sum_rc, 2),
        "sum_misc_charge": round(sum_mc, 2),
        "sum_ride_plus_misc": round(sum_rc + sum_mc, 2),
        "sum_total_fare": round(sum_tf, 2),
        "aggregate_abs_diff": round(aggregate_diff, 8),
        "cancelled_rows_with_any_fare": int(
            (
                cancelled["ride_charge"].notna()
                | cancelled["misc_charge"].notna()
                | cancelled["total_fare"].notna()
            ).sum()
        ),
    }

    # 2. Fare vs distance & duration plausibility (overall & per service)
    valid_econ = tf.notna() & dist.notna() & dur.notna() & (dist > 0) & (dur > 0)
    fare_per_km = tf[valid_econ] / dist[valid_econ]
    fare_per_min = tf[valid_econ] / dur[valid_econ]

    overall_plausibility = {
        "completed_valid_rows": int(valid_econ.sum()),
        "ride_charge_vs_distance_pearson_r": round(float(np.corrcoef(rc[valid_econ], dist[valid_econ])[0, 1]), 6),
        "ride_charge_vs_distance_spearman_rho": round(_spearman_corr(rc[valid_econ], dist[valid_econ]), 6),
        "total_fare_vs_distance_pearson_r": round(float(np.corrcoef(tf[valid_econ], dist[valid_econ])[0, 1]), 6),
        "total_fare_vs_distance_spearman_rho": round(_spearman_corr(tf[valid_econ], dist[valid_econ]), 6),
        "total_fare_vs_duration_pearson_r": round(float(np.corrcoef(tf[valid_econ], dur[valid_econ])[0, 1]), 6),
        "total_fare_vs_duration_spearman_rho": round(_spearman_corr(tf[valid_econ], dur[valid_econ]), 6),
        "misc_charge_vs_ride_charge_pearson_r": round(float(np.corrcoef(mc[valid_econ], rc[valid_econ])[0, 1]), 6),
        "fare_per_km_stats": {
            "min": round(float(fare_per_km.min()), 2),
            "p05": round(float(np.percentile(fare_per_km, 5)), 2),
            "p25": round(float(np.percentile(fare_per_km, 25)), 2),
            "median": round(float(fare_per_km.median()), 2),
            "mean": round(float(fare_per_km.mean()), 2),
            "p75": round(float(np.percentile(fare_per_km, 75)), 2),
            "p95": round(float(np.percentile(fare_per_km, 95)), 2),
            "max": round(float(fare_per_km.max()), 2),
            "rows_gt_100_per_km": int((fare_per_km > 100.0).sum()),
            "rows_lt_5_per_km": int((fare_per_km < 5.0).sum()),
        },
        "fare_per_min_stats": {
            "min": round(float(fare_per_min.min()), 2),
            "median": round(float(fare_per_min.median()), 2),
            "mean": round(float(fare_per_min.mean()), 2),
            "max": round(float(fare_per_min.max()), 2),
        },
    }

    # 3. Service-level financial breakdown (testing parcel comparability & service pricing tiers)
    by_service: list[dict[str, Any]] = []
    for svc in sorted(df_typed["services"].dropna().unique()):
        svc_all = df_typed[df_typed["services"] == svc]
        svc_comp = completed[completed["services"] == svc]
        s_rc = pd.to_numeric(svc_comp["ride_charge"], errors="coerce").dropna()
        s_mc = pd.to_numeric(svc_comp["misc_charge"], errors="coerce").dropna()
        s_tf = pd.to_numeric(svc_comp["total_fare"], errors="coerce").dropna()
        s_dist = pd.to_numeric(svc_comp["distance"], errors="coerce").dropna()
        s_dur = pd.to_numeric(svc_comp["duration"], errors="coerce").dropna()
        s_fpk = s_tf / s_dist.loc[s_tf.index]

        by_service.append(
            {
                "service": str(svc),
                "total_rides": int(len(svc_all)),
                "completed_rides": int(len(svc_comp)),
                "cancelled_rides": int(len(svc_all) - len(svc_comp)),
                "cancellation_rate_pct": round(100.0 * (len(svc_all) - len(svc_comp)) / len(svc_all), 2),
                "gross_total_fare": round(float(s_tf.sum()), 2),
                "share_of_gross_fare_pct": round(100.0 * float(s_tf.sum()) / sum_tf, 2) if sum_tf else 0.0,
                "mean_ride_charge": round(float(s_rc.mean()), 2),
                "mean_misc_charge": round(float(s_mc.mean()), 2),
                "mean_total_fare": round(float(s_tf.mean()), 2),
                "median_total_fare": round(float(s_tf.median()), 2),
                "std_total_fare": round(float(s_tf.std(ddof=1)), 2),
                "min_total_fare": round(float(s_tf.min()), 2),
                "max_total_fare": round(float(s_tf.max()), 2),
                "mean_distance_km": round(float(s_dist.mean()), 2),
                "mean_duration_min": round(float(s_dur.mean()), 2),
                "median_fare_per_km": round(float(s_fpk.median()), 2),
                "fare_distance_pearson_r": round(float(np.corrcoef(s_tf, s_dist.loc[s_tf.index])[0, 1]), 6),
            }
        )

    # 4. Payment method breakdown (completed rides)
    by_payment: list[dict[str, Any]] = []
    for pm in sorted(completed["payment_method"].dropna().unique()):
        pm_df = completed[completed["payment_method"] == pm]
        p_tf = pd.to_numeric(pm_df["total_fare"], errors="coerce").dropna()
        by_payment.append(
            {
                "payment_method": str(pm),
                "completed_rides": int(len(pm_df)),
                "share_of_completed_pct": round(100.0 * len(pm_df) / len(completed), 2) if len(completed) else 0.0,
                "gross_total_fare": round(float(p_tf.sum()), 2),
                "share_of_gross_fare_pct": round(100.0 * float(p_tf.sum()) / sum_tf, 2) if sum_tf else 0.0,
                "mean_total_fare": round(float(p_tf.mean()), 2),
                "median_total_fare": round(float(p_tf.median()), 2),
            }
        )

    # 5. Platform revenue governance assessment
    platform_revenue_gaps = {
        "commission_or_take_rate_present": False,
        "driver_payout_present": False,
        "gst_or_tax_breakdown_present": False,
        "promo_discount_or_subsidy_present": False,
        "cancellation_fee_present": False,
        "currency_column_present": False,
        "currency_assumption": "INR (assumed from Bangalore context; not explicitly encoded in schema)",
        "defensible_metric_label": "Gross Completed Booking Value / Gross Fare Value (NOT Rapido Net Revenue)",
    }

    return {
        "reconciliation": reconciliation,
        "overall_plausibility": overall_plausibility,
        "by_service": by_service,
        "by_payment_method": by_payment,
        "platform_revenue_governance": platform_revenue_gaps,
    }
