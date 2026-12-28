"""Deterministic analytical charts for Phase 0 audit evidence."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def _apply_style() -> None:
    plt.rcParams.update(
        {
            "figure.dpi": 150,
            "savefig.dpi": 150,
            "font.size": 9.5,
            "axes.titlesize": 11,
            "axes.titleweight": "bold",
            "axes.labelsize": 9.5,
            "axes.edgecolor": "#CCCCCC",
            "axes.grid": True,
            "grid.alpha": 0.3,
            "grid.linestyle": "--",
        }
    )


def generate_phase0_charts(
    df_typed: pd.DataFrame,
    audit_bundle: dict,
    charts_dir: Path,
) -> list[Path]:
    """Generate focused, high-value Phase 0 diagnostic charts."""
    _apply_style()
    charts_dir.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []

    # Chart 1: Service Category Mix & Status Breakdown
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))
    svc_df = pd.DataFrame(audit_bundle["financial_audit"]["by_service"]).sort_values(
        "total_rides", ascending=True
    )
    y = np.arange(len(svc_df))
    ax1.barh(y, svc_df["completed_rides"], color="#1F77B4", label="Completed")
    ax1.barh(
        y,
        svc_df["cancelled_rides"],
        left=svc_df["completed_rides"],
        color="#D62728",
        alpha=0.85,
        label="Cancelled",
    )
    ax1.set_yticks(y)
    ax1.set_yticklabels(svc_df["service"])
    ax1.set_xlabel("Ride Count")
    ax1.set_title("Ride Volume by Service & Completion Status")
    ax1.legend(loc="lower right", frameon=True)
    for idx, row in enumerate(svc_df.itertuples()):
        ax1.text(
            row.total_rides + 250,
            idx,
            f"{row.total_rides:,} ({row.cancellation_rate_pct:.1f}% canc.)",
            va="center",
            fontsize=8.5,
        )
    ax1.set_xlim(0, svc_df["total_rides"].max() * 1.32)

    # Panel 2: Mean vs Median Total Fare across Services (proving flat synthetic pricing)
    x = np.arange(len(svc_df))
    w = 0.36
    ax2.bar(x - w / 2, svc_df["mean_total_fare"], width=w, color="#2CA02C", label="Mean Total Fare")
    ax2.bar(x + w / 2, svc_df["median_total_fare"], width=w, color="#FF7F0E", label="Median Total Fare")
    ax2.set_xticks(x)
    ax2.set_xticklabels(svc_df["service"], rotation=20, ha="right")
    ax2.set_ylabel("Fare (Assumed INR)")
    ax2.set_title("Completed Fare Parity Across Services (Synthetic Flatness)")
    ax2.set_ylim(0, 700)
    ax2.legend(loc="upper right", frameon=True)
    for i, row in enumerate(svc_df.itertuples()):
        ax2.text(i - w / 2, row.mean_total_fare + 12, f"{row.mean_total_fare:.0f}", ha="center", fontsize=8)
        ax2.text(i + w / 2, row.median_total_fare + 12, f"{row.median_total_fare:.0f}", ha="center", fontsize=8)

    fig.tight_layout()
    p1 = charts_dir / "01_service_mix_and_fare_parity.png"
    fig.savefig(p1, bbox_inches="tight")
    plt.close(fig)
    saved.append(p1)

    # Chart 2: Temporal Uniformity Audit (Daily Volume + Hourly Distribution)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.6))
    daily = pd.Series(audit_bundle["temporal_audit"]["daily_counts"]).sort_index()
    daily_dates = pd.to_datetime(daily.index)
    mean_daily = daily.mean()
    ax1.plot(daily_dates, daily.values, color="#1F77B4", linewidth=1.6, marker="o", markersize=3)
    ax1.axhline(mean_daily, color="#D62728", linestyle="--", linewidth=1.2, label=f"Mean = {mean_daily:.1f}/day")
    earliest_d = audit_bundle["temporal_audit"]["earliest_date"]
    latest_d = audit_bundle["temporal_audit"]["latest_date"]
    n_days = audit_bundle["temporal_audit"]["distinct_dates_count"]
    ax1.set_title(f"Daily Ride Volume ({n_days}-Day Window: {earliest_d} to {latest_d})")
    ax1.set_xlabel("Date")
    ax1.set_ylabel("Rides per Day")
    ax1.tick_params(axis="x", rotation=30)
    ax1.set_ylim(0, daily.max() * 1.2)
    ax1.legend(loc="lower right")

    hourly_dict = audit_bundle["temporal_audit"]["time_audit"]["hourly_distribution"]
    hours = [int(h) for h in sorted(hourly_dict.keys())]
    h_counts = [hourly_dict[f"{h:02d}"]["ride_count"] for h in hours]
    expected_h = sum(h_counts) / 24.0
    ax2.bar(hours, h_counts, color="#4C78A8", alpha=0.85, label="Observed Hourly Rides")
    ax2.axhline(expected_h, color="#D62728", linestyle="--", linewidth=1.4, label=f"Uniform Expected ({expected_h:.0f})")
    chi2_info = audit_bundle["temporal_audit"]["time_audit"]["hourly_uniformity_chi2"]
    ax2.set_title(f"Hourly Distribution vs Uniform (chi2={chi2_info['chi2']:.2f}, p={chi2_info['p_value']:.3f})")
    ax2.set_xlabel("Hour of Day (00-23)")
    ax2.set_ylabel("Ride Count")
    ax2.set_xticks(range(0, 24, 2))
    ax2.set_ylim(0, max(h_counts) * 1.2)
    ax2.legend(loc="lower right")

    fig.tight_layout()
    p2 = charts_dir / "02_temporal_uniformity_audit.png"
    fig.savefig(p2, bbox_inches="tight")
    plt.close(fig)
    saved.append(p2)

    # Chart 3: Financial Plausibility — Total Fare vs Distance & Fare-per-km Distribution
    completed = df_typed[df_typed["ride_status"] == "completed"].dropna(subset=["distance", "total_fare"])
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8))
    # Deterministic sample of 5,000 points for readable scatter
    sample = completed.sample(n=min(5000, len(completed)), random_state=42)
    ax1.scatter(sample["distance"], sample["total_fare"], s=6, alpha=0.25, color="#1F77B4", edgecolors="none")
    r_val = audit_bundle["financial_audit"]["overall_plausibility"]["total_fare_vs_distance_pearson_r"]
    ax1.set_title(f"Completed Total Fare vs Distance (n=5,000 sample, r = {r_val:.4f})")
    ax1.set_xlabel("Distance (km)")
    ax1.set_ylabel("Total Fare (Assumed INR)")

    fpk = completed["total_fare"] / completed["distance"]
    fpk_clipped = fpk.clip(upper=150)
    ax2.hist(fpk_clipped, bins=40, color="#FF7F0E", alpha=0.85, edgecolor="white")
    ax2.axvline(float(fpk.median()), color="#1F77B4", linestyle="--", linewidth=1.4, label=f"Median = {fpk.median():.1f}/km")
    ax2.axvline(100.0, color="#D62728", linestyle=":", linewidth=1.4, label=">100/km Extreme Threshold")
    ax2.set_title("Implied Fare per km Distribution (Clipped at 150 for Visibility)")
    ax2.set_xlabel("Total Fare / Distance (INR per km)")
    ax2.set_ylabel("Completed Ride Count")
    ax2.legend(loc="upper right")

    fig.tight_layout()
    p3 = charts_dir / "03_financial_fare_vs_distance.png"
    fig.savefig(p3, bbox_inches="tight")
    plt.close(fig)
    saved.append(p3)

    # Chart 4: Physical / Kinematic Plausibility — Implied Average Speed
    valid_kin = df_typed.dropna(subset=["distance", "duration"])
    speed_kmh = valid_kin["distance"] / (valid_kin["duration"] / 60.0)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8))
    ax1.hist(speed_kmh.clip(upper=150), bins=50, color="#54A24B", alpha=0.85, edgecolor="white")
    ax1.axvline(60.0, color="#D62728", linestyle="--", linewidth=1.5, label="60 km/h Urban Plausibility Ceiling")
    pct_gt60 = audit_bundle["quality_audit"]["kinematic_plausibility"]["rows_speed_gt_60_kmh_pct"]
    ax1.set_title(f"Implied Avg Speed Distribution ({pct_gt60:.1f}% > 60 km/h)")
    ax1.set_xlabel("Implied Average Speed (km/h, clipped at 150)")
    ax1.set_ylabel("Ride Count")
    ax1.legend(loc="upper right")

    # Distance vs Duration scatter proving independence
    sample_kin = valid_kin.sample(n=min(5000, len(valid_kin)), random_state=42)
    r_kin = audit_bundle["quality_audit"]["kinematic_plausibility"]["distance_duration_pearson_r"]
    ax2.scatter(sample_kin["duration"], sample_kin["distance"], s=6, alpha=0.25, color="#9467BD", edgecolors="none")
    ax2.set_title(f"Distance vs Duration (n=5,000 sample, r = {r_kin:.4f})")
    ax2.set_xlabel("Duration (minutes)")
    ax2.set_ylabel("Distance (km)")

    fig.tight_layout()
    p4 = charts_dir / "04_kinematic_speed_plausibility.png"
    fig.savefig(p4, bbox_inches="tight")
    plt.close(fig)
    saved.append(p4)

    return saved
