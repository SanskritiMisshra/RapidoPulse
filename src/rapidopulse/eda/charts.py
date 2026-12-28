"""Publication-grade deterministic Matplotlib charts for Phase 1 Business EDA."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from rapidopulse.eda.config import OBSERVED_PAYMENT_METHODS, SERVICE_ORDER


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
            "grid.alpha": 0.28,
            "grid.linestyle": "--",
        }
    )


def generate_phase1_charts(
    df: pd.DataFrame,
    metrics: dict[str, Any],
    charts_dir: Path,
) -> list[Path]:
    """Generate 6 high-value Phase 1 business EDA & operational diagnostic charts."""
    _apply_style()
    charts_dir.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []

    # 1. Service Volume & Gross Completed Booking Value (Passenger vs Parcel)
    svc_df = pd.DataFrame(metrics["service_performance"]["by_service"])
    line_df = pd.DataFrame(metrics["service_performance"]["by_service_line"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.8))
    y = np.arange(len(svc_df))
    colors_svc = ["#1B4F72" if l == "Passenger Mobility" else "#D35400" for l in svc_df["service_line"]]
    ax1.barh(y, svc_df["completed_gross_fare_inr"] / 1e6, color=colors_svc, alpha=0.9)
    ax1.set_yticks(y)
    ax1.set_yticklabels(svc_df["service"])
    ax1.invert_yaxis()
    ax1.set_xlabel("Completed Gross Booking Value (Assumed INR Millions)")
    ax1.set_title("Gross Completed Booking Value by Service\n(Blue = Passenger Mobility | Orange = Parcel Logistics)")
    for i, r in enumerate(svc_df.itertuples()):
        ax1.text(
            r.completed_gross_fare_inr / 1e6 + 0.12,
            i,
            f"INR {r.completed_gross_fare_inr/1e6:.2f}M ({r.gross_fare_share_pct:.1f}%)",
            va="center",
            fontsize=8.5,
        )
    ax1.set_xlim(0, (svc_df["completed_gross_fare_inr"].max() / 1e6) * 1.38)

    x2 = np.arange(len(line_df))
    bars = ax2.bar(x2, line_df["completed_gross_fare_inr"] / 1e6, color=["#1B4F72", "#D35400"], width=0.5)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(line_df["service_line"])
    ax2.set_ylabel("Completed Gross Booking Value (INR Millions)")
    ax2.set_title("Passenger Mobility vs Parcel Logistics Split\n(NOT Rapido Net Revenue)")
    for bar, r in zip(bars, line_df.itertuples()):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.4,
            f"INR {r.completed_gross_fare_inr/1e6:.2f}M\n({r.gross_fare_share_pct:.1f}% | {r.completed_bookings:,} rides)",
            ha="center",
            fontsize=8.5,
        )
    ax2.set_ylim(0, (line_df["completed_gross_fare_inr"].max() / 1e6) * 1.25)

    fig.tight_layout()
    p1 = charts_dir / "01_service_volume_and_gross_fare.png"
    fig.savefig(p1, bbox_inches="tight")
    plt.close(fig)
    saved.append(p1)

    # 2. Fare Distribution, Component Share & Fare-per-km Outliers
    comp = df[df["is_completed"]]
    fare_bands = pd.DataFrame(metrics["fare_analysis"]["fare_bands"])
    fpk_bands = pd.DataFrame(metrics["fare_analysis"]["fare_per_km_bands"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.8))
    x1 = np.arange(len(fare_bands))
    ax1.bar(x1, fare_bands["completed_bookings"], color="#2E86C1", alpha=0.9)
    ax1.set_xticks(x1)
    ax1.set_xticklabels(fare_bands["fare_band_inr"], rotation=18, ha="right")
    ax1.set_ylabel("Completed Bookings")
    ax1.set_title("Completed Fare Band Distribution (Uniform Profile)\nBase Charge 95.44% | Misc Charge 4.56%")
    for i, r in enumerate(fare_bands.itertuples()):
        ax1.text(i, r.completed_bookings + 180, f"{r.completed_bookings:,}\n({r.booking_share_pct:.1f}%)", ha="center", fontsize=8)
    ax1.set_ylim(0, fare_bands["completed_bookings"].max() * 1.22)

    x2 = np.arange(len(fpk_bands))
    bar_cols = ["#C0392B" if lbl in ("<= 5 /km", "> 100 /km") else "#28B463" for lbl in fpk_bands["fare_per_km_band"]]
    ax2.bar(x2, fpk_bands["completed_bookings"], color=bar_cols, alpha=0.9)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(fpk_bands["fare_per_km_band"], rotation=18, ha="right")
    ax2.set_ylabel("Completed Bookings")
    ax2.set_title("Fare-per-km Ratio Distribution (Red = Extreme Ratio Tails)\n4,164 rides >100/km | 3,051 rides <=5/km")
    for i, r in enumerate(fpk_bands.itertuples()):
        ax2.text(i, r.completed_bookings + 220, f"{r.completed_bookings:,}\n({r.share_pct:.1f}%)", ha="center", fontsize=8)
    ax2.set_ylim(0, fpk_bands["completed_bookings"].max() * 1.22)

    fig.tight_layout()
    p2 = charts_dir / "02_fare_distribution_and_components.png"
    fig.savefig(p2, bbox_inches="tight")
    plt.close(fig)
    saved.append(p2)

    # 3. Temporal Normalization: Monthly Complete vs Partial & DOW Raw vs Normalized
    mo_df = pd.DataFrame(metrics["temporal_analysis"]["monthly"])
    dow_df = pd.DataFrame(metrics["temporal_analysis"]["day_of_week"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.8))
    x1 = np.arange(len(mo_df))
    w = 0.36
    mo_cols = ["#1B4F72" if s == "Complete Month" else "#AEB6BF" for s in mo_df["month_status"]]
    ax1.bar(x1, mo_df["avg_bookings_per_active_day"], color=mo_cols, width=0.52)
    ax1.set_xticks(x1)
    ax1.set_xticklabels([f"{r.year_month}\n({r.month_status}: {r.observed_days}/{r.calendar_days}d)" for r in mo_df.itertuples()])
    ax1.set_ylabel("Avg Bookings per Active Day")
    ax1.set_title("Monthly Daily-Rate Normalization\n(Prevents Partial-Month Distortion)")
    ax1.set_ylim(0, 1050)
    for i, r in enumerate(mo_df.itertuples()):
        ax1.text(
            i,
            r.avg_bookings_per_active_day + 18,
            f"{r.avg_bookings_per_active_day:.1f}/day\n(Total: {r.total_bookings:,})",
            ha="center",
            fontsize=8.5,
        )

    x2 = np.arange(len(dow_df))
    ax2.bar(x2 - w / 2, dow_df["total_bookings"] / 10.0, width=w, color="#BDC3C7", label="Raw Total / 10 (Unnormalized Trap)")
    ax2.bar(x2 + w / 2, dow_df["avg_bookings_per_occurrence"], width=w, color="#2E86C1", label="Normalized Avg / Occurrence")
    ax2.set_xticks(x2)
    ax2.set_xticklabels([d[:3] + f"\n({n}x)" for d, n in zip(dow_df["day_of_week"], dow_df["calendar_occurrences"])])
    ax2.set_ylabel("Bookings (Scaled Raw vs Per-Occurrence Avg)")
    ax2.set_title("Day-of-Week: Raw Occurrence Trap vs Normalized Daily Rate\n(Mon-Fri occur 9x; Sat-Sun occur 8x)")
    ax2.set_ylim(0, 1050)
    ax2.legend(loc="lower right", fontsize=8)

    fig.tight_layout()
    p3 = charts_dir / "03_temporal_monthly_and_dow_normalization.png"
    fig.savefig(p3, bbox_inches="tight")
    plt.close(fig)
    saved.append(p3)

    # 4. Service x Hour-of-Day Booking Heatmap
    ct = pd.crosstab(df["services"], df["hour_24"]).reindex(index=list(SERVICE_ORDER), columns=range(24), fill_value=0)
    ct_pct = ct.div(ct.sum(axis=1), axis=0) * 100.0

    fig, ax = plt.subplots(figsize=(13, 4.2))
    im = ax.imshow(ct_pct.values, aspect="auto", cmap="YlGnBu", vmin=3.4, vmax=5.0)
    ax.set_yticks(range(len(SERVICE_ORDER)))
    ax.set_yticklabels(SERVICE_ORDER)
    ax.set_xticks(range(24))
    ax.set_xticklabels([f"{h:02d}" for h in range(24)])
    ax.set_xlabel("Hour of Day (00 - 23)")
    ax.set_title("Service-Specific Hourly Share (%) — Flat Across All 24 Hours (Uniform Expected = 4.17%/hr)")
    cbar = fig.colorbar(im, ax=ax, pad=0.02)
    cbar.set_label("% of Service Daily Bookings")
    for r_i in range(ct_pct.shape[0]):
        for c_i in range(ct_pct.shape[1]):
            val = ct_pct.values[r_i, c_i]
            ax.text(c_i, r_i, f"{val:.1f}", ha="center", va="center", fontsize=6.8, color="black" if val < 4.5 else "white")

    fig.tight_layout()
    p4 = charts_dir / "04_service_hourly_heatmap.png"
    fig.savefig(p4, bbox_inches="tight")
    plt.close(fig)
    saved.append(p4)

    # 5. Top 15 Derived Base Bangalore Localities (Pickup vs Drop)
    comb_df = pd.DataFrame(metrics["location_analysis"]["top_combined_base_localities"]).head(15)
    fig, ax = plt.subplots(figsize=(11.5, 5.5))
    y = np.arange(len(comb_df))
    h = 0.38
    ax.barh(y - h / 2, comb_df["pickup_bookings"], height=h, color="#1F618D", label="Derived Pickup Bookings")
    ax.barh(y + h / 2, comb_df["drop_bookings"], height=h, color="#48C9B0", label="Derived Drop Bookings")
    ax.set_yticks(y)
    ax.set_yticklabels(comb_df["derived_base_locality"])
    ax.invert_yaxis()
    ax.set_xlabel("Booking Count (Derived Base Locality — No GPS Coordinates)")
    ax.set_title("Top 15 Derived Base Bangalore Localities (Stripped of 88 Synthetic Suffixes)\nTop 7 Areas Show ~2x Volume (610-675 vs ~320) — Duplicate Entry Artifact in Generator List")
    ax.legend(loc="lower right")
    ax.set_xlim(0, max(comb_df["pickup_bookings"].max(), comb_df["drop_bookings"].max()) * 1.15)

    fig.tight_layout()
    p5 = charts_dir / "05_top_derived_base_localities.png"
    fig.savefig(p5, bbox_inches="tight")
    plt.close(fig)
    saved.append(p5)

    # 6. Operational Speed Bands & Payment Mix by Service
    spd_df = pd.DataFrame(metrics["operational_analysis"]["speed_bands"])
    pay_svc_df = pd.DataFrame(metrics["payment_analysis"]["by_service_completed"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 4.9))
    y1 = np.arange(len(spd_df))
    spd_colors = ["#C0392B" if a else "#2E86C1" for a in spd_df["is_anomaly_band"]]
    ax1.barh(y1, spd_df["completed_bookings"], color=spd_colors, alpha=0.9)
    ax1.set_yticks(y1)
    ax1.set_yticklabels(spd_df["speed_band"], fontsize=8.5)
    ax1.invert_yaxis()
    ax1.set_xlabel("Completed Bookings")
    ax1.set_title("Completed Rides by Implied Speed Band\n(Red = Speed Anomaly Bands <3 or >60 km/h)")
    for i, r in enumerate(spd_df.itertuples()):
        ax1.text(r.completed_bookings + 150, i, f"{r.completed_bookings:,} ({r.completed_share_pct:.1f}%)", va="center", fontsize=8)
    ax1.set_xlim(0, spd_df["completed_bookings"].max() * 1.32)

    x2 = np.arange(len(pay_svc_df))
    bottom = np.zeros(len(pay_svc_df))
    pm_colors = ["#1B4F72", "#2874A6", "#5DADE2", "#A9CCE3"]
    for pm, col in zip(OBSERVED_PAYMENT_METHODS, pm_colors):
        vals = pay_svc_df[f"{pm}_pct"].to_numpy()
        ax2.bar(x2, vals, bottom=bottom, label=pm, color=col)
        bottom += vals
    ax2.set_xticks(x2)
    ax2.set_xticklabels(pay_svc_df["service"], rotation=18, ha="right")
    ax2.set_ylabel("Share of Completed Rides (%)")
    ax2.set_ylim(0, 112)
    ax2.set_title("Payment Method Share by Service (Completed Rides)\nNote: Cash & Credit/Debit Card Are Absent in Source")
    ax2.legend(loc="upper center", ncol=4, fontsize=8, frameon=True)

    fig.tight_layout()
    p6 = charts_dir / "06_operational_speed_and_payment_mix.png"
    fig.savefig(p6, bbox_inches="tight")
    plt.close(fig)
    saved.append(p6)

    return saved
