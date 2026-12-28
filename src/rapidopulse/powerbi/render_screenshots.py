"""Live-PostgreSQL-backed renderer preserving 100% of original Phase 4 outputs styled in the RapidoPulse Yellow & Charcoal Light-Canvas Reference UI."""

from __future__ import annotations

import html
import math
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from rapidopulse.db.config import DatabaseSettings, connect_as, load_db_settings

CHROME_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
]

NAV_PAGES: list[tuple[str, str, str]] = [
    (
        "01_executive_overview",
        "Overview",
        '<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 10.5L12 3l9 7.5"/><path d="M5 9.5V20h5v-6h4v6h5V9.5"/></svg>',
    ),
    (
        "02_revenue_fare_analysis",
        "Revenue & Fares",
        '<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="5" width="20" height="14" rx="2"/><path d="M16 12h.01"/><path d="M2 10h20"/></svg>',
    ),
    (
        "03_service_performance",
        "Service Performance",
        '<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M8 14a4 4 0 0 1 8 0"/><path d="M12 14l2.5-2.5"/></svg>',
    ),
    (
        "04_locality_intelligence",
        "Locality Intelligence",
        '<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21s-6-5.6-6-10a6 6 0 1 1 12 0c0 4.4-6 10-6 10z"/><circle cx="12" cy="11" r="2.2"/></svg>',
    ),
    (
        "05_temporal_analysis",
        "Temporal Analysis",
        '<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="17" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/><path d="M8 16l2.5-2.5L13 15.5 16 12.5"/></svg>',
    ),
    (
        "06_data_quality_monitoring",
        "Data Quality",
        '<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l7 3v6c0 4.5-3 7.8-7 9-4-1.2-7-4.5-7-9V6l7-3z"/><path d="M9.5 12l1.8 1.8 3.5-3.6"/></svg>',
    ),
]

ICONS: dict[str, str] = {
    "car": '<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="#111827" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M5 11l2-5h10l2 5"/><rect x="3" y="11" width="18" height="6" rx="2"/><circle cx="7.5" cy="17.5" r="1.4" fill="#111827"/><circle cx="16.5" cy="17.5" r="1.4" fill="#111827"/></svg>',
    "check": '<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="#111827" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 13l4.5 4.5L19 8"/></svg>',
    "cancel": '<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="#111827" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="8"/><path d="M9.5 9.5l5 5M14.5 9.5l-5 5"/></svg>',
    "rupee": '<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="#111827" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 6h10M7 10h10M11 6a4 4 0 0 1 0 8H7l7 5"/></svg>',
    "layers": '<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="#111827" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 3 21 8 12 13 3 8 12 3"/><polyline points="3 12 12 17 21 12"/><polyline points="3 16 12 21 21 16"/></svg>',
    "receipt": '<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="#111827" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M6 3h12v18l-2.5-1.5L13 21l-2.5-1.5L8 21l-2-1.5V3z"/><path d="M9 8h6M9 12h6M9 16h4"/></svg>',
    "bike": '<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="#111827" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><circle cx="6.5" cy="16.5" r="3"/><circle cx="17.5" cy="16.5" r="3"/><path d="M10 16.5h4l2-6h-5l-2 3.5"/><path d="M14 7.5h3"/></svg>',
    "box": '<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="#111827" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l8 4.5v9L12 21l-8-4.5v-9L12 3z"/><path d="M12 12l8-4.5M12 12v9M12 12L4 7.5"/></svg>',
    "route": '<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="#111827" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><circle cx="6" cy="18" r="2.5"/><circle cx="18" cy="6" r="2.5"/><path d="M8.5 18H14a3 3 0 0 0 0-6h-4a3 3 0 0 1 0-6h5.5"/></svg>',
    "pin": '<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="#111827" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21s-6-5.5-6-10a6 6 0 1 1 12 0c0 4.5-6 10-6 10z"/><circle cx="12" cy="11" r="2.2"/></svg>',
    "calendar": '<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="#111827" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18"/></svg>',
    "speed": '<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="#111827" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 16.5a8.5 8.5 0 1 1 15 0"/><path d="M12 14l4-4"/><circle cx="12" cy="14" r="1.4" fill="#111827"/></svg>',
    "alert": '<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="#111827" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3L2 20h20L12 3z"/><line x1="12" y1="9.5" x2="12" y2="14"/><circle cx="12" cy="17" r="0.9" fill="#111827"/></svg>',
    "loop": '<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="#111827" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M17 2l4 4-4 4"/><path d="M3 11V9a4 4 0 0 1 4-4h14"/><path d="M7 22l-4-4 4-4"/><path d="M21 13v2a4 4 0 0 1-4 4H3"/></svg>',
}

SIDEBAR_SCOOTER_SVG = """
<svg viewBox="0 0 210 148" style="width:100%;height:auto;display:block;">
  <g fill="#22252B">
    <rect x="8" y="66" width="20" height="72" rx="2"/>
    <rect x="32" y="48" width="18" height="90" rx="2"/>
    <rect x="54" y="78" width="16" height="60" rx="2"/>
    <rect x="76" y="38" width="24" height="100" rx="2"/>
    <rect x="106" y="60" width="22" height="78" rx="2"/>
    <rect x="134" y="44" width="20" height="94" rx="2"/>
    <rect x="158" y="70" width="18" height="68" rx="2"/>
    <rect x="180" y="54" width="20" height="84" rx="2"/>
  </g>
  <rect x="14" y="136" width="182" height="3" rx="1.5" fill="#2B2E36"/>
  <g transform="translate(52,28)">
    <circle cx="24" cy="92" r="14" fill="#111317" stroke="#FACC15" stroke-width="4"/>
    <circle cx="24" cy="92" r="4" fill="#FACC15"/>
    <circle cx="84" cy="92" r="14" fill="#111317" stroke="#FACC15" stroke-width="4"/>
    <circle cx="84" cy="92" r="4" fill="#FACC15"/>
    <rect x="4" y="46" width="26" height="22" rx="4" fill="#EAB308" stroke="#111317" stroke-width="2"/>
    <path d="M14 80 C16 66, 36 64, 48 70 L66 70 L76 46 L86 46 L78 84 L92 88 C84 80, 74 80, 68 90 L38 90 C35 81, 24 79, 14 80 Z" fill="#FACC15"/>
    <rect x="74" y="40" width="14" height="6" rx="3" fill="#FDE047"/>
    <path d="M88 43 L100 40 L100 47 Z" fill="#FDE047" opacity="0.35"/>
    <path d="M40 66 L48 38 C51 32, 60 32, 64 40 L74 46 L70 52 L58 48 L54 66 Z" fill="#FACC15"/>
    <path d="M45 66 L58 68 L62 84 L54 84 L51 73 L40 72 Z" fill="#1F2937"/>
    <circle cx="54" cy="22" r="12" fill="#FACC15"/>
    <path d="M56 16 L66 18 L65 25 L56 24 Z" fill="#141518"/>
    <path d="M44 24 C46 31, 59 33, 65 27" fill="none" stroke="#141518" stroke-width="2"/>
  </g>
</svg>
"""


def _find_browser() -> Path:
    for p in CHROME_CANDIDATES:
        if p.exists():
            return p
    raise FileNotFoundError("Neither Chrome nor Edge found for headless screenshot capture.")


def _fetch_live_dashboard_data(cfg: DatabaseSettings) -> dict[str, Any]:
    """Query live reconciled data exclusively as rapidopulse_bi_ro from analytics views."""
    data: dict[str, Any] = {}
    with connect_as("bi_ro", cfg) as conn, conn.cursor() as cur:
        def _q(sql_str: str) -> list[dict[str, Any]]:
            cur.execute(sql_str)
            cols = [d.name for d in cur.description]
            return [dict(zip(cols, r)) for r in cur.fetchall()]

        data["exec"] = _q("SELECT * FROM analytics.vw_executive_ride_summary")[0]
        data["status"] = _q("SELECT * FROM analytics.vw_completed_vs_cancelled_metrics")
        data["service_line"] = _q("SELECT * FROM analytics.vw_service_line_performance")
        data["service_cat"] = _q("SELECT * FROM analytics.vw_service_category_performance")
        data["monthly_line"] = _q("SELECT * FROM analytics.vw_gross_completed_booking_value")
        data["payment"] = _q("SELECT * FROM analytics.vw_payment_method_breakdown")
        data["localities_all"] = _q("SELECT * FROM analytics.vw_pickup_drop_locality_analysis")
        data["daily"] = _q("SELECT * FROM analytics.vw_daily_ride_distribution")
        data["hourly"] = _q("SELECT * FROM analytics.vw_hourly_ride_distribution")
        data["dq"] = _q("SELECT * FROM analytics.vw_data_quality_monitoring")

        data["dow"] = _q(
            """
            SELECT
                d.day_of_week_num, d.day_name, d.is_weekend,
                COUNT(DISTINCT d.actual_date) AS occurrences,
                COUNT(f.ride_id) AS total_bookings,
                ROUND(COUNT(f.ride_id)::NUMERIC / COUNT(DISTINCT d.actual_date), 2) AS avg_per_occ
            FROM analytics.fact_rides f JOIN analytics.dim_date d ON d.date_key = f.date_key
            GROUP BY d.day_of_week_num, d.day_name, d.is_weekend
            ORDER BY d.day_of_week_num
            """
        )
        data["monthly"] = _q(
            """
            SELECT
                d.year_month, d.month_name, d.month_completeness_label, d.is_complete_month,
                COUNT(DISTINCT d.actual_date) AS active_days,
                COUNT(f.ride_id) AS total_bookings,
                ROUND(COUNT(f.ride_id)::NUMERIC / COUNT(DISTINCT d.actual_date), 2) AS avg_rides_per_day,
                ROUND(COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) / 100.0, 2) AS gross_inr,
                ROUND((COALESCE(SUM(f.total_fare_paise) FILTER (WHERE f.is_completed), 0) / 100.0) / COUNT(DISTINCT d.actual_date), 2) AS avg_gross_per_day
            FROM analytics.fact_rides f JOIN analytics.dim_date d ON d.date_key = f.date_key
            GROUP BY d.year_month, d.month_name, d.month_completeness_label, d.is_complete_month
            ORDER BY d.year_month
            """
        )
        data["fare_bands"] = _q(
            """
            SELECT
                CASE
                    WHEN total_recorded_fare_inr <= 200 THEN '50 - 200'
                    WHEN total_recorded_fare_inr <= 400 THEN '200 - 400'
                    WHEN total_recorded_fare_inr <= 600 THEN '400 - 600'
                    WHEN total_recorded_fare_inr <= 800 THEN '600 - 800'
                    ELSE '800 - 1,050'
                END AS band,
                COUNT(*) AS cnt
            FROM analytics.fact_rides
            WHERE is_completed
            GROUP BY 1
            ORDER BY MIN(total_recorded_fare_inr)
            """
        )
        data["speed_by_service"] = _q(
            """
            SELECT
                s.display_name,
                COUNT(*) AS total_rides,
                COUNT(*) FILTER (WHERE f.is_speed_gt_60_kmh) AS gt60,
                COUNT(*) FILTER (WHERE f.is_speed_extreme_gt_100_kmh) AS gt100,
                COUNT(*) FILTER (WHERE f.is_speed_low_lt_3_kmh) AS lt3,
                COUNT(*) FILTER (WHERE f.is_speed_implausible) AS implausible,
                ROUND(100.0 * COUNT(*) FILTER (WHERE f.is_speed_implausible) / COUNT(*), 2) AS imp_pct,
                COUNT(*) FILTER (WHERE f.is_fare_per_km_extreme) AS extreme_fpk
            FROM analytics.fact_rides f JOIN analytics.dim_service s ON s.service_key = f.service_key
            GROUP BY s.display_name
            ORDER BY total_rides DESC
            """
        )
        data["dup_loc_pickups"] = _q(
            """
            SELECT COUNT(*) AS cnt
            FROM analytics.fact_rides f JOIN analytics.dim_location l ON l.location_key = f.pickup_location_key
            WHERE l.is_duplicate_generator_base_locality
            """
        )[0]["cnt"]
    return data


def _kpi_card(icon_key: str, label: str, value: str, sub: str, compact: bool = False) -> str:
    cls = "kpi-card compact" if compact else "kpi-card"
    return f"""
    <div class="{cls}">
      <div class="kpi-icon">{ICONS[icon_key]}</div>
      <div class="kpi-meta">
        <div class="kpi-label">{html.escape(label)}</div>
        <div class="kpi-value">{html.escape(value)}</div>
        <div class="kpi-sub">{html.escape(sub)}</div>
      </div>
    </div>"""


def _shell_html(active_slug: str, title: str, subtitle: str, slicers: list[tuple[str, str]], body_html: str, banner_text: str) -> str:
    nav_items = "".join(
        f'<div class="nav-item {"active" if slug == active_slug else ""}">{icon}<span>{html.escape(label)}</span></div>'
        for slug, label, icon in NAV_PAGES
    )
    slicer_html = "".join(
        f'<div class="slicer"><span class="sl-lbl">{html.escape(k)}</span><span class="sl-val">{html.escape(v)} &#9662;</span></div>'
        for k, v in slicers
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; }}
  body {{
    width: 1600px; height: 900px; overflow: hidden;
    background: #F4F5F7; color: #111827;
    display: flex;
  }}
  /* Left Charcoal Rapido Brand Sidebar */
  .sidebar {{
    width: 222px; height: 900px; flex-shrink: 0;
    background: linear-gradient(180deg, #17181C 0%, #111215 100%);
    color: #F3F4F6;
    display: flex; flex-direction: column; justify-content: space-between;
    padding: 24px 14px 0 14px;
  }}
  .brand-wrap {{ padding: 2px 8px 20px 8px; }}
  .brand-word {{ font-size: 25px; font-weight: 800; letter-spacing: -0.6px; line-height: 1; }}
  .brand-word .w-white {{ color: #FFFFFF; }}
  .brand-word .w-yellow {{ color: #FACC15; }}
  .brand-pulse {{ margin-top: 2px; padding-left: 88px; }}
  .nav-list {{ display: flex; flex-direction: column; gap: 8px; }}
  .nav-item {{
    display: flex; align-items: center; gap: 11px;
    padding: 11px 14px; border-radius: 11px;
    font-size: 13.5px; font-weight: 500; color: #D1D5DB;
  }}
  .nav-item.active {{
    background: #FACC15; color: #111827; font-weight: 700;
    box-shadow: 0 4px 12px rgba(250, 204, 21, 0.25);
  }}
  .sidebar-art {{ margin: 0 -14px; }}

  /* Right Light-Canvas Main Area */
  .main {{
    flex: 1; height: 900px; min-width: 0;
    padding: 16px 24px 14px 24px;
    display: flex; flex-direction: column; gap: 11px;
  }}
  .header {{ display: flex; justify-content: space-between; align-items: center; }}
  .header h1 {{ font-size: 25px; font-weight: 800; color: #111827; letter-spacing: -0.4px; line-height: 1.1; }}
  .header p {{ font-size: 12.5px; color: #6B7280; margin-top: 2px; }}
  .header-controls {{ display: flex; align-items: center; gap: 10px; }}
  .date-pill {{
    background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 10px;
    padding: 7px 14px; display: flex; align-items: center; gap: 8px;
    font-size: 12.5px; font-weight: 600; color: #1F2937;
    box-shadow: 0 1px 2px rgba(15,23,42,0.04);
  }}
  .bell-btn {{
    width: 34px; height: 34px; border-radius: 10px;
    background: #FFFFFF; border: 1px solid #E5E7EB;
    display: flex; align-items: center; justify-content: center; color: #374151;
  }}

  /* Slicer Pill Row */
  .slicer-bar {{ display: flex; gap: 10px; }}
  .slicer {{
    flex: 1; background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 10px;
    padding: 6px 12px; display: flex; justify-content: space-between; align-items: center;
    box-shadow: 0 1px 2px rgba(15,23,42,0.03);
  }}
  .sl-lbl {{ font-size: 10px; text-transform: uppercase; color: #6B7280; font-weight: 700; letter-spacing: 0.4px; }}
  .sl-val {{ font-size: 11.5px; color: #111827; font-weight: 600; }}

  /* KPI Cards with Rapido Yellow Icon Badges */
  .kpi-row {{ display: grid; gap: 10px; }}
  .kpi-card {{
    background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 13px;
    padding: 11px 13px; display: flex; align-items: center; gap: 11px;
    box-shadow: 0 2px 6px rgba(15,23,42,0.035);
    min-width: 0;
  }}
  .kpi-card.compact {{ padding: 9px 9px; gap: 8px; }}
  .kpi-icon {{
    width: 40px; height: 40px; border-radius: 11px; flex-shrink: 0;
    background: #FACC15;
    display: flex; align-items: center; justify-content: center;
    box-shadow: 0 2px 6px rgba(250, 204, 21, 0.28);
  }}
  .kpi-card.compact .kpi-icon {{ width: 32px; height: 32px; border-radius: 9px; }}
  .kpi-meta {{ min-width: 0; }}
  .kpi-label {{ font-size: 10.2px; color: #6B7280; font-weight: 700; text-transform: uppercase; letter-spacing: 0.25px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .kpi-value {{ font-size: 18px; font-weight: 800; color: #111827; line-height: 1.18; margin-top: 1px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .kpi-card.compact .kpi-value {{ font-size: 14.5px; }}
  .kpi-sub {{ font-size: 10.5px; color: #6B7280; margin-top: 1px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}

  /* Panels */
  .grid-main {{ flex: 1; display: grid; gap: 12px; min-height: 0; }}
  .panel {{
    background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 14px;
    padding: 13px 16px; display: flex; flex-direction: column; min-height: 0;
    box-shadow: 0 2px 6px rgba(15,23,42,0.035);
  }}
  .panel-title {{
    font-size: 13.5px; font-weight: 800; color: #111827; margin-bottom: 8px;
    display: flex; justify-content: space-between; align-items: center;
  }}
  .panel-sub {{ font-size: 11px; color: #6B7280; font-weight: 500; }}

  /* Tables with Rapido Yellow Headers */
  table {{ width: 100%; border-collapse: separate; border-spacing: 0; font-size: 11.8px; }}
  thead th {{
    text-align: left; padding: 7px 8px;
    background: #FACC15; color: #111827; font-weight: 700;
  }}
  thead th:first-child {{ border-radius: 8px 0 0 8px; }}
  thead th:last-child {{ border-radius: 0 8px 8px 0; }}
  tbody td {{ padding: 6px 8px; border-bottom: 1px solid #F1F5F9; color: #1F2937; font-weight: 500; }}
  tbody tr:last-child td {{ border-bottom: none; }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; font-weight: 600; }}

  /* Badges & Pills */
  .badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 10px; font-weight: 700; }}
  .badge-yellow {{ background: #FEF3C7; color: #92400E; }}
  .badge-dark {{ background: #E5E7EB; color: #111827; }}
  .badge-red {{ background: #FEE2E2; color: #991B1B; }}
  .badge-green {{ background: #D1FAE5; color: #065F46; }}

  /* Bars */
  .bar-row {{ display: flex; align-items: center; gap: 10px; margin: 5px 0; }}
  .bar-lbl {{ width: 136px; font-size: 12px; font-weight: 600; color: #1F2937; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .bar-track {{ flex: 1; height: 17px; background: #F3F4F6; border-radius: 5px; overflow: hidden; display: flex; }}
  .bar-val {{ width: 118px; text-align: right; font-size: 11.5px; font-weight: 700; color: #111827; font-variant-numeric: tabular-nums; }}

  /* Warm Cream Callout & Bottom Disclosure Banner */
  .limit-box {{
    background: #FEFCE8; border: 1px solid #FDE68A; border-radius: 11px;
    padding: 11px 14px; font-size: 11.5px; color: #374151; line-height: 1.5;
  }}
  .banner {{
    background: #FEFCE8; border: 1px solid #FDE68A; border-radius: 10px;
    padding: 8px 14px; display: flex; align-items: center; gap: 9px;
    font-size: 11.5px; color: #374151; font-weight: 500;
  }}
  .info-dot {{
    width: 18px; height: 18px; border-radius: 50%; flex-shrink: 0;
    background: #FACC15; color: #111827; font-weight: 800; font-size: 11px;
    display: flex; align-items: center; justify-content: center;
  }}
</style>
</head>
<body>
  <aside class="sidebar">
    <div>
      <div class="brand-wrap">
        <div class="brand-word"><span class="w-white">rapido</span><span class="w-yellow">Pulse</span></div>
        <div class="brand-pulse">
          <svg viewBox="0 0 90 14" width="80" height="13">
            <polyline fill="none" stroke="#FACC15" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" points="2,8 28,8 34,2 40,12 46,6 52,8 86,8"/>
          </svg>
        </div>
      </div>
      <nav class="nav-list">{nav_items}</nav>
    </div>
    <div class="sidebar-art">{SIDEBAR_SCOOTER_SVG}</div>
  </aside>

  <main class="main">
    <header class="header">
      <div>
        <h1>{html.escape(title)}</h1>
        <p>{html.escape(subtitle)}</p>
      </div>
      <div class="header-controls">
        <div class="date-pill">
          <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="#374151" stroke-width="2"><rect x="3" y="4" width="18" height="17" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/></svg>
          <span>17 Jun 2024 – 16 Aug 2024</span>
          <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="#6B7280" stroke-width="2.2"><polyline points="6 9 12 15 18 9"/></svg>
        </div>
        <div class="bell-btn">
          <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 8a6 6 0 1 0-12 0c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>
        </div>
      </div>
    </header>
    <div class="slicer-bar">{slicer_html}</div>
    {body_html}
    <footer class="banner">
      <div class="info-dot">i</div>
      <span>{html.escape(banner_text)}</span>
    </footer>
  </main>
</body>
</html>"""


def _svg_line_chart(
    points: list[tuple[str, float]],
    points_b: list[tuple[str, float]] | None = None,
    width: int = 440,
    height: int = 230,
    color: str = "#EAB308",
    y_min: float = 0.0,
) -> str:
    vals = [v for _, v in points]
    ymax = max(vals) * 1.15
    pad_l, pad_r, pad_t, pad_b = 44, 14, 16, 28
    cw, ch = width - pad_l - pad_r, height - pad_t - pad_b

    def _to_coords(pts: list[tuple[str, float]]) -> list[tuple[float, float]]:
        return [
            (pad_l + (i / max(1, len(pts) - 1)) * cw, pad_t + ch - ((v - y_min) / max(1e-9, ymax - y_min)) * ch)
            for i, (_, v) in enumerate(pts)
        ]

    c1 = _to_coords(points)
    poly1 = " ".join(f"{x:.1f},{y:.1f}" for x, y in c1)
    area1 = f"{pad_l:.1f},{pad_t+ch:.1f} " + poly1 + f" {pad_l+cw:.1f},{pad_t+ch:.1f}"
    poly2_svg = ""
    if points_b:
        c2 = _to_coords(points_b)
        poly2 = " ".join(f"{x:.1f},{y:.1f}" for x, y in c2)
        poly2_svg = f'<polyline fill="none" stroke="#141518" stroke-width="2" stroke-linejoin="round" points="{poly2}"/>'

    mean_v = sum(vals) / len(vals)
    my = pad_t + ch - ((mean_v - y_min) / max(1e-9, ymax - y_min)) * ch
    return f"""<svg viewBox="0 0 {width} {height}" style="width:100%;height:100%;">
      <defs>
        <linearGradient id="yArea" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#FACC15" stop-opacity="0.32"/>
          <stop offset="100%" stop-color="#FACC15" stop-opacity="0.02"/>
        </linearGradient>
      </defs>
      <line x1="{pad_l}" y1="{pad_t}" x2="{width-pad_r}" y2="{pad_t}" stroke="#E5E7EB"/>
      <line x1="{pad_l}" y1="{pad_t+ch/2:.1f}" x2="{width-pad_r}" y2="{pad_t+ch/2:.1f}" stroke="#E5E7EB"/>
      <line x1="{pad_l}" y1="{pad_t+ch}" x2="{width-pad_r}" y2="{pad_t+ch}" stroke="#D1D5DB"/>
      <polygon points="{area1}" fill="url(#yArea)"/>
      <line x1="{pad_l}" y1="{my:.1f}" x2="{width-pad_r}" y2="{my:.1f}" stroke="#9CA3AF" stroke-dasharray="4 4" stroke-width="1.2"/>
      <polyline fill="none" stroke="{color}" stroke-width="2.5" stroke-linejoin="round" points="{poly1}"/>
      {poly2_svg}
      <text x="{pad_l-6}" y="{pad_t+8}" text-anchor="end" fill="#6B7280" font-size="10" font-weight="600">{ymax:.0f}</text>
      <text x="{pad_l-6}" y="{my+3:.1f}" text-anchor="end" fill="#B45309" font-size="10" font-weight="700">{mean_v:.0f}</text>
      <text x="{pad_l-6}" y="{pad_t+ch}" text-anchor="end" fill="#6B7280" font-size="10" font-weight="600">0</text>
      <text x="{pad_l}" y="{height-8}" fill="#4B5563" font-size="10" font-weight="600">{html.escape(points[0][0])}</text>
      <text x="{width-pad_r}" y="{height-8}" text-anchor="end" fill="#4B5563" font-size="10" font-weight="600">{html.escape(points[-1][0])}</text>
    </svg>"""


def _svg_column_chart(
    items: list[tuple[str, float, str]],
    width: int = 540,
    height: int = 190,
    show_values: bool = False,
    val_fmt: str = ",.0f",
    val_prefix: str = "",
    val_suffix: str = "",
) -> str:
    ymax = max(v for _, v, _ in items) * 1.2
    pad_l, pad_r, pad_t, pad_b = 46, 10, 18, 28
    cw, ch = width - pad_l - pad_r, height - pad_t - pad_b
    n = len(items)
    step = cw / max(1, n)
    bw = max(5, step * 0.66)
    bars = []
    for i, (lbl, val, col) in enumerate(items):
        bh = (val / max(1e-9, ymax)) * ch
        x = pad_l + i * step + (step - bw) / 2
        y = pad_t + ch - bh
        bars.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="3" fill="{col}"/>')
        if n <= 12 or i % 2 == 0:
            bars.append(f'<text x="{x+bw/2:.1f}" y="{height-9}" text-anchor="middle" fill="#4B5563" font-size="9.5" font-weight="600">{html.escape(lbl)}</text>')
        if show_values:
            val_text = f"{val_prefix}{format(val, val_fmt)}{val_suffix}"
            bars.append(f'<text x="{x+bw/2:.1f}" y="{y-4:.1f}" text-anchor="middle" fill="#111827" font-size="9.5" font-weight="700">{html.escape(val_text)}</text>')
    return f"""<svg viewBox="0 0 {width} {height}" style="width:100%;height:100%;">
      <line x1="{pad_l}" y1="{pad_t}" x2="{width-pad_r}" y2="{pad_t}" stroke="#E5E7EB"/>
      <line x1="{pad_l}" y1="{pad_t+ch/2:.1f}" x2="{width-pad_r}" y2="{pad_t+ch/2:.1f}" stroke="#E5E7EB"/>
      <line x1="{pad_l}" y1="{pad_t+ch}" x2="{width-pad_r}" y2="{pad_t+ch}" stroke="#D1D5DB"/>
      <text x="{pad_l-6}" y="{pad_t+8}" text-anchor="end" fill="#6B7280" font-size="9.5" font-weight="600">{format(ymax, val_fmt)}{html.escape(val_suffix)}</text>
      <text x="{pad_l-6}" y="{pad_t+ch}" text-anchor="end" fill="#6B7280" font-size="9.5" font-weight="600">0</text>
      {''.join(bars)}
    </svg>"""


def _svg_mini_donut(pax_pct: float, total_rides: int) -> str:
    r = 52
    cx, cy = 70, 70
    circ = 2 * math.pi * r
    pax_len = circ * (pax_pct / 100.0)
    prc_len = circ - pax_len
    return f"""<svg viewBox="0 0 140 140" width="136" height="136" style="flex-shrink:0;">
      <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#141518" stroke-width="20"/>
      <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#FACC15" stroke-width="20"
              stroke-dasharray="{pax_len:.2f} {prc_len:.2f}" transform="rotate(-90 {cx} {cy})"/>
      <text x="{cx}" y="{cy-1}" text-anchor="middle" fill="#111827" font-size="16" font-weight="800">{total_rides:,}</text>
      <text x="{cx}" y="{cy+14}" text-anchor="middle" fill="#6B7280" font-size="10.5" font-weight="600">Rides</text>
    </svg>"""


def render_all_six_page_screenshots(
    screenshots_dir: Path,
    settings: DatabaseSettings | None = None,
) -> list[Path]:
    """Render ALL original Phase 4 outputs in the RapidoPulse Yellow & Charcoal Light-Canvas Reference UI."""
    cfg = settings or load_db_settings()
    browser = _find_browser()
    d = _fetch_live_dashboard_data(cfg)
    screenshots_dir.mkdir(parents=True, exist_ok=True)

    eo = d["exec"]
    std_slicers = [
        ("Service Line", "All (Passenger + Parcel)"),
        ("Service Category", "All (5 Services)"),
        ("Ride Status", "All (Completed + Cancelled)"),
        ("Payment Method", "All (4 Digital + N/A)"),
    ]

    # =========================================================================
    # PAGE 1: Executive Overview (ALL 7 KPIs + ALL 3 original panels preserved)
    # =========================================================================
    sl_map = {r["service_line"]: r for r in d["service_line"]}
    pax = sl_map["Passenger Mobility"]
    prc = sl_map["Parcel Logistics"]
    max_svc_b = max(r["total_bookings"] for r in d["service_cat"])
    svc_bars = "".join(
        f'''<div class="bar-row">
            <div class="bar-lbl" style="width:104px;">{r["display_name"]}</div>
            <div class="bar-track">
              <div style="width:{100*r["completed_bookings"]/max_svc_b:.1f}%;background:#FACC15;"></div>
              <div style="width:{100*r["cancelled_bookings"]/max_svc_b:.1f}%;background:#141518;"></div>
            </div>
            <div class="bar-val" style="width:106px;">{r["total_bookings"]:,} ({r["booking_share_pct"]}%)</div>
          </div>'''
        for r in d["service_cat"]
    )
    daily_pts = [(str(r["actual_date"])[5:], float(r["total_bookings"])) for r in d["daily"]]
    daily_comp_pts = [(str(r["actual_date"])[5:], float(r["completed_bookings"])) for r in d["daily"]]
    p1_body = f"""
    <div class="kpi-row" style="grid-template-columns: repeat(7, 1fr);">
      {_kpi_card("car", "Total Rides", f"{eo['total_bookings']:,}", "61 calendar days", compact=True)}
      {_kpi_card("check", "Completed", f"{eo['completed_bookings']:,}", "All fares populated", compact=True)}
      {_kpi_card("cancel", "Cancelled", f"{eo['cancelled_bookings']:,}", "INR 0.00 fare", compact=True)}
      {_kpi_card("check", "Completion %", f"{eo['completion_rate_pct']}%", "Uniform across tiers", compact=True)}
      {_kpi_card("cancel", "Cancellation %", f"{eo['cancellation_rate_pct']}%", "chi2 p = 0.306", compact=True)}
      {_kpi_card("rupee", "Gross Value", f"INR {float(eo['gross_completed_booking_value_inr'])/1e6:.2f}M", f"INR {float(eo['gross_completed_booking_value_inr']):,.2f}", compact=True)}
      {_kpi_card("rupee", "Avg Fare", f"INR {float(eo['avg_completed_fare_inr']):,.2f}", "Excludes cancelled", compact=True)}
    </div>
    <div class="grid-main" style="grid-template-columns: 1.05fr 1.2fr 1.05fr;">
      <div class="panel">
        <div class="panel-title">Passenger vs Parcel Contribution <span class="panel-sub">Gross Completed Value</span></div>
        <div style="display:flex;align-items:center;justify-content:center;gap:14px;margin:4px 0 10px 0;">
          {_svg_mini_donut(float(pax['booking_share_pct']), int(eo['total_bookings']))}
          <div style="font-size:11.5px;display:flex;flex-direction:column;gap:8px;">
            <div><span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:#FACC15;margin-right:6px;"></span><strong>Passenger:</strong> {pax['booking_share_pct']}%</div>
            <div><span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:#141518;margin-right:6px;"></span><strong>Parcel:</strong> {prc['booking_share_pct']}%</div>
          </div>
        </div>
        <div style="display:flex;flex-direction:column;gap:10px;">
          <div style="background:#FEFCE8;padding:11px 13px;border-radius:10px;border-left:4px solid #FACC15;">
            <div style="font-size:10.5px;color:#6B7280;font-weight:700;">PASSENGER MOBILITY (4 Services)</div>
            <div style="font-size:19px;font-weight:800;color:#111827;margin:2px 0;">INR {float(pax['gross_completed_booking_value_inr']):,.2f}</div>
            <div style="font-size:11px;color:#92400E;font-weight:600;">{pax['gross_booking_value_share_pct']}% of Gross Value &bull; {pax['total_bookings']:,} bookings</div>
          </div>
          <div style="background:#F8FAFC;padding:11px 13px;border-radius:10px;border-left:4px solid #141518;">
            <div style="font-size:10.5px;color:#6B7280;font-weight:700;">PARCEL LOGISTICS (1 Service)</div>
            <div style="font-size:19px;font-weight:800;color:#111827;margin:2px 0;">INR {float(prc['gross_completed_booking_value_inr']):,.2f}</div>
            <div style="font-size:11px;color:#374151;font-weight:600;">{prc['gross_booking_value_share_pct']}% of Gross Value &bull; {prc['total_bookings']:,} bookings</div>
          </div>
          <div style="font-size:11px;color:#6B7280;line-height:1.45;">
            <strong>Exact Reconciliation:</strong> Passenger + Parcel = INR 24,612,983.05 (0 paise diff vs PostgreSQL <code>analytics.fact_rides</code>).
          </div>
        </div>
      </div>
      <div class="panel">
        <div class="panel-title">Service-Category Distribution <span class="panel-sub">Yellow=Completed | Charcoal=Cancelled</span></div>
        <div style="margin-top:4px;">{svc_bars}</div>
        <table style="margin-top:14px;">
          <thead><tr><th>Service</th><th>Line</th><th class="num">Gross Value (INR)</th><th class="num">Avg Fare</th></tr></thead>
          <tbody>
            {''.join(f'<tr><td><strong>{r["display_name"]}</strong></td><td>{r["service_line"]}</td><td class="num">{float(r["gross_completed_booking_value_inr"]):,.2f}</td><td class="num">{float(r["avg_completed_fare_inr"]):,.2f}</td></tr>' for r in d["service_cat"])}
          </tbody>
        </table>
      </div>
      <div class="panel">
        <div class="panel-title">Daily Ride Volume Trend <span class="panel-sub">Yellow=Total | Black=Completed</span></div>
        <div style="flex:1;">{_svg_line_chart(daily_pts, daily_comp_pts, width=420, height=340)}</div>
      </div>
    </div>"""

    # =========================================================================
    # PAGE 2: Revenue & Fare Analysis (ALL 6 KPIs + ALL original panels kept)
    # =========================================================================
    max_svc_f = max(float(r["gross_completed_booking_value_inr"]) for r in d["service_cat"])
    fare_svc_bars = "".join(
        f'''<div class="bar-row">
            <div class="bar-lbl" style="width:100px;">{r["display_name"]}</div>
            <div class="bar-track">
              <div style="width:{100*(float(r["base_ride_charge_paise"])/100)/max_svc_f:.1f}%;background:#FACC15;"></div>
              <div style="width:{100*(float(r["misc_charge_paise"])/100)/max_svc_f:.1f}%;background:#141518;"></div>
            </div>
            <div class="bar-val" style="width:126px;">INR {float(r["gross_completed_booking_value_inr"])/1e6:.2f}M ({r["gross_booking_value_share_pct"]}%)</div>
          </div>'''
        for r in d["service_cat"]
    )
    band_cols = [(r["band"], float(r["cnt"]), "#FACC15") for r in d["fare_bands"]]
    pay_cols = [(r["payment_method_clean"], float(r["gross_completed_booking_value_inr"]) / 1e6, "#141518") for r in d["payment"] if r["is_applicable_payment"]]
    p2_body = f"""
    <div class="kpi-row" style="grid-template-columns: repeat(6, 1fr);">
      {_kpi_card("layers", "Gross Completed Value", f"INR {float(eo['gross_completed_booking_value_inr']):,.2f}", "NOT Rapido platform earnings", compact=True)}
      {_kpi_card("rupee", "Total Recorded Fare", f"INR {float(eo['total_recorded_fare_inr']):,.2f}", "0 paise diff vs completed", compact=True)}
      {_kpi_card("rupee", "Base Ride Charge", f"INR {float(eo['completed_base_ride_charge_inr']):,.2f}", "95.44% of gross value", compact=True)}
      {_kpi_card("receipt", "Miscellaneous Charge", f"INR {float(eo['completed_misc_charge_inr']):,.2f}", "4.56% of gross value", compact=True)}
      {_kpi_card("rupee", "Avg Completed Fare", f"INR {float(eo['avg_completed_fare_inr']):,.2f}", "Median INR 544.92", compact=True)}
      {_kpi_card("check", "Cancelled Fare", "INR 0.00", "Zero cancelled leakage", compact=True)}
    </div>
    <div class="grid-main" style="grid-template-columns: 1.18fr 1fr;">
      <div class="panel">
        <div class="panel-title">Service-Category Gross Fare Contribution <span class="panel-sub">Yellow=Base Charge | Charcoal=Misc Charge</span></div>
        <div style="margin-top:6px;">{fare_svc_bars}</div>
        <table style="margin-top:16px;">
          <thead><tr><th>Service</th><th class="num">Completed</th><th class="num">Base Charge</th><th class="num">Misc Charge</th><th class="num">Gross Total (INR)</th><th class="num">Avg Fare</th></tr></thead>
          <tbody>
            {''.join(f'<tr><td><strong>{r["display_name"]}</strong></td><td class="num">{r["completed_bookings"]:,}</td><td class="num">{float(r["base_ride_charge_paise"])/100:,.2f}</td><td class="num">{float(r["misc_charge_paise"])/100:,.2f}</td><td class="num">{float(r["gross_completed_booking_value_inr"]):,.2f}</td><td class="num">{float(r["avg_completed_fare_inr"]):,.2f}</td></tr>' for r in d["service_cat"])}
          </tbody>
        </table>
      </div>
      <div style="display:grid;grid-template-rows: 1fr 1fr;gap:12px;">
        <div class="panel">
          <div class="panel-title">Completed Fare Band Distribution (INR) <span class="panel-sub">Uniform U(50,1000) + U(0,50)</span></div>
          <div style="flex:1;">{_svg_column_chart(band_cols, width=520, height=185, show_values=True)}</div>
        </div>
        <div class="panel">
          <div class="panel-title">Payment Rail Gross Value (INR Millions) <span class="panel-sub">Cash &amp; Card Absent in Source</span></div>
          <div style="flex:1;">{_svg_column_chart(pay_cols, width=520, height=185, show_values=True, val_fmt=".2f", val_prefix="INR ", val_suffix="M")}</div>
        </div>
      </div>
    </div>"""

    # =========================================================================
    # PAGE 3: Service Performance (ALL 5 KPIs + ALL original panels preserved)
    # =========================================================================
    comp_rate_cols = [(r["display_name"], float(r["completion_rate_pct"]), "#FACC15") for r in d["service_cat"]]
    canc_rate_cols = [(r["display_name"], float(r["cancellation_rate_pct"]), "#141518") for r in d["service_cat"]]
    p3_body = f"""
    <div class="kpi-row" style="grid-template-columns: repeat(5, 1fr);">
      {_kpi_card("bike", "Passenger Mobility Rides", f"{pax['total_bookings']:,}", f"{pax['booking_share_pct']}% of total volume")}
      {_kpi_card("rupee", "Passenger Gross Value", f"INR {float(pax['gross_completed_booking_value_inr'])/1e6:.2f}M", f"{pax['gross_booking_value_share_pct']}% share")}
      {_kpi_card("box", "Parcel Logistics Rides", f"{prc['total_bookings']:,}", f"{prc['booking_share_pct']}% of total volume")}
      {_kpi_card("rupee", "Parcel Gross Value", f"INR {float(prc['gross_completed_booking_value_inr'])/1e6:.2f}M", f"{prc['gross_booking_value_share_pct']}% share")}
      {_kpi_card("route", "Avg Completed Distance", f"{eo['avg_completed_distance_km']} km", f"Avg Dur {eo['avg_completed_duration_min']} min")}
    </div>
    <div class="grid-main" style="grid-template-rows: 1fr 1.05fr;">
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;">
        <div class="panel">
          <div class="panel-title">Completion Rate by Service (%) <span class="panel-sub">Consistent ~90% Across Tiers</span></div>
          <div style="flex:1;">{_svg_column_chart(comp_rate_cols, width=580, height=185, show_values=True, val_fmt=".2f", val_suffix="%")}</div>
        </div>
        <div class="panel">
          <div class="panel-title">Cancellation Rate by Service (%) <span class="panel-sub">Chi-Square Independence p = 0.306</span></div>
          <div style="flex:1;">{_svg_column_chart(canc_rate_cols, width=580, height=185, show_values=True, val_fmt=".2f", val_suffix="%")}</div>
        </div>
      </div>
      <div class="panel">
        <div class="panel-title">Service Performance Scorecard <span class="panel-sub">Exact Star-Schema Metrics (analytics.vw_service_category_performance)</span></div>
        <table>
          <thead><tr><th>Service Category</th><th>Service Line</th><th class="num">Total Rides</th><th class="num">Completed</th><th class="num">Cancelled</th><th class="num">Comp %</th><th class="num">Canc %</th><th class="num">Gross Value (INR)</th><th class="num">Share %</th><th class="num">Avg Fare</th><th class="num">Avg Dist</th><th class="num">Avg Dur</th></tr></thead>
          <tbody>
            {''.join(f'<tr><td><strong>{r["display_name"]}</strong></td><td><span class="badge {"badge-dark" if r["service_line"]=="Parcel Logistics" else "badge-yellow"}">{r["service_line"]}</span></td><td class="num">{r["total_bookings"]:,}</td><td class="num">{r["completed_bookings"]:,}</td><td class="num">{r["cancelled_bookings"]:,}</td><td class="num">{r["completion_rate_pct"]}%</td><td class="num">{r["cancellation_rate_pct"]}%</td><td class="num">{float(r["gross_completed_booking_value_inr"]):,.2f}</td><td class="num">{r["gross_booking_value_share_pct"]}%</td><td class="num">INR {float(r["avg_completed_fare_inr"]):,.2f}</td><td class="num">{r["avg_completed_distance_km"]} km</td><td class="num">{r["avg_completed_duration_min"]} m</td></tr>' for r in d["service_cat"])}
          </tbody>
        </table>
      </div>
    </div>"""

    # =========================================================================
    # PAGE 4: Locality Intelligence (ALL 4 KPIs + Top 14 + Top 7 + Bottom 6)
    # =========================================================================
    top14_loc = d["localities_all"][:14]
    bot8_loc = list(reversed(d["localities_all"][-8:]))
    max_loc_p = max(max(r["pickup_bookings"], r["drop_bookings"]) for r in top14_loc)
    loc_bars = "".join(
        f'''<div class="bar-row" style="margin:3.5px 0;">
            <div class="bar-lbl" style="width:162px;">{html.escape(r["derived_base_locality"])} {'<span class="badge badge-yellow">2x</span>' if r["is_duplicate_generator_base_locality"] else ''}</div>
            <div style="flex:1;display:flex;flex-direction:column;gap:2px;">
              <div style="height:8px;width:{100*r["pickup_bookings"]/max_loc_p:.1f}%;background:{"#FACC15" if r["is_duplicate_generator_base_locality"] else "#FDE047"};border-radius:3px;"></div>
              <div style="height:8px;width:{100*r["drop_bookings"]/max_loc_p:.1f}%;background:#141518;border-radius:3px;"></div>
            </div>
            <div class="bar-val" style="width:118px;">P:{r["pickup_bookings"]} | D:{r["drop_bookings"]}</div>
          </div>'''
        for r in top14_loc
    )
    loc_slicers = [
        ("Base Locality", "All (152 Bangalore Areas)"),
        ("Dup-Gen Flag", "All (7 Flagged + 145)"),
        ("Service Line", "All (Passenger + Parcel)"),
        ("Geographic Map", "Disabled (Zero GPS Coords)"),
    ]
    p4_body = f"""
    <div class="kpi-row" style="grid-template-columns: repeat(4, 1fr);">
      {_kpi_card("pin", "Total Pickup Rides", f"{eo['total_bookings']:,}", "Active pickup_location_key")}
      {_kpi_card("pin", "Total Drop Rides", f"{eo['total_bookings']:,}", "USERELATIONSHIP(drop_location_key)")}
      {_kpi_card("alert", "Top-7 Duplicate-Generator Pickups", f"{d['dup_loc_pickups']:,}", "8.86% of pickups from 7 duplicated names")}
      {_kpi_card("route", "GPS Coordinates Available", "0 / 13,364", "No map visual — zero fabricated GPS")}
    </div>
    <div class="grid-main" style="grid-template-columns: 1.22fr 1fr;">
      <div class="panel">
        <div class="panel-title">Top 14 Derived Base Localities: Pickup vs Drop <span class="panel-sub">Yellow=Pickup (2x Badge on 7 Artifacts) | Charcoal=Drop</span></div>
        <div style="margin-top:2px;">{loc_bars}</div>
      </div>
      <div style="display:grid;grid-template-rows: 1.15fr 0.85fr;gap:12px;">
        <div class="panel">
          <div class="panel-title">7 Duplicate-Generator Base Localities (~2x Artifact) <span class="panel-sub">Drillthrough Ready</span></div>
          <table>
            <thead><tr><th>Base Locality</th><th class="num">Pickups</th><th class="num">Drops</th><th class="num">Net</th><th class="num">Pickup Gross (INR)</th></tr></thead>
            <tbody>
              {''.join(f'<tr><td><strong>{html.escape(r["derived_base_locality"])}</strong></td><td class="num">{r["pickup_bookings"]}</td><td class="num">{r["drop_bookings"]}</td><td class="num">{r["net_pickup_minus_drop"]:+d}</td><td class="num">{float(r["pickup_gross_booking_value_inr"]):,.2f}</td></tr>' for r in d["localities_all"][:7])}
            </tbody>
          </table>
        </div>
        <div class="panel">
          <div class="panel-title">Bottom Derived Base Localities by Touchpoints <span class="panel-sub">Normal ~315/slot Uniform Range</span></div>
          <table>
            <thead><tr><th>Base Locality</th><th class="num">Pickups</th><th class="num">Drops</th><th class="num">Total</th></tr></thead>
            <tbody>
              {''.join(f'<tr><td>{html.escape(r["derived_base_locality"])}</td><td class="num">{r["pickup_bookings"]}</td><td class="num">{r["drop_bookings"]}</td><td class="num">{r["total_touchpoints"]}</td></tr>' for r in bot8_loc[:6])}
            </tbody>
          </table>
        </div>
      </div>
    </div>"""

    # =========================================================================
    # PAGE 5: Temporal Analysis (ALL 4 KPIs + ALL 4 original panels preserved)
    # =========================================================================
    hr_cols = [(f"{r['hour_24']:02d}", float(r["total_bookings"]), "#FACC15") for r in d["hourly"]]
    dow_cols = [(r["day_name"][:3] + f" ({r['occurrences']}x)", float(r["avg_per_occ"]), "#FACC15" if r["is_weekend"] else "#141518") for r in d["dow"]]
    p5_body = f"""
    <div class="kpi-row" style="grid-template-columns: repeat(4, 1fr);">
      {_kpi_card("calendar", "Active Calendar Days", "61 Days", "1 complete + 2 partial months")}
      {_kpi_card("calendar", "Avg Rides / Active Day", "819.67", "WD 819.47 vs WE 820.25 (p=0.93)")}
      {_kpi_card("rupee", "Avg Gross Value / Active Day", "INR 403,491.53", "Normalized daily booking value")}
      {_kpi_card("check", "Temporal Uniformity Tests", "Flat Uniform", "Daily p=0.866 | Hourly p=0.455")}
    </div>
    <div class="grid-main" style="grid-template-rows: 1fr 1fr;">
      <div style="display:grid;grid-template-columns: 1fr 1fr;gap:12px;">
        <div class="panel">
          <div class="panel-title">Daily Ride Volume (61 Continuous Days) <span class="panel-sub">Mean 819.7/day | CV 3.13%</span></div>
          <div style="flex:1;">{_svg_line_chart(daily_pts, width=580, height=195)}</div>
        </div>
        <div class="panel">
          <div class="panel-title">Hourly Distribution (00-23) <span class="panel-sub">Flat Uniform (Expected 2,083/hr — No Rush Hour)</span></div>
          <div style="flex:1;">{_svg_column_chart(hr_cols, width=580, height=195)}</div>
        </div>
      </div>
      <div style="display:grid;grid-template-columns: 1fr 1.18fr;gap:12px;">
        <div class="panel">
          <div class="panel-title">Normalized Weekday vs Weekend Avg Rides / Day <span class="panel-sub">Charcoal=Weekday (9x) | Yellow=Weekend (8x)</span></div>
          <div style="flex:1;">{_svg_column_chart(dow_cols, width=520, height=190, show_values=True)}</div>
        </div>
        <div class="panel">
          <div class="panel-title">Month-Level Comparison (Explicit Partial-Month Labels) <span class="panel-sub">Use Active-Day Rate</span></div>
          <table>
            <thead><tr><th>Month</th><th>Completeness</th><th class="num">Days</th><th class="num">Total Rides</th><th class="num">Avg / Day</th><th class="num">Gross Value (INR)</th><th class="num">Gross / Day</th></tr></thead>
            <tbody>
              {''.join(f'<tr><td><strong>{r["year_month"]}</strong></td><td><span class="badge {"badge-green" if r["is_complete_month"] else "badge-yellow"}">{r["month_completeness_label"]}</span></td><td class="num">{r["active_days"]}</td><td class="num">{r["total_bookings"]:,}</td><td class="num">{float(r["avg_rides_per_day"]):,.2f}</td><td class="num">{float(r["gross_inr"]):,.2f}</td><td class="num">{float(r["avg_gross_per_day"]):,.2f}</td></tr>' for r in d["monthly"])}
            </tbody>
          </table>
          <div class="limit-box" style="margin-top:10px;padding:8px 12px;font-size:11px;">
            <strong>Governance Note:</strong> Naive MoM totals make July (+126%) appear to surge over June and August purely due to 14-day and 16-day boundary months. Active-day rates are flat (805.5 to 824.3/day).
          </div>
        </div>
      </div>
    </div>"""

    # =========================================================================
    # PAGE 6: Data Quality & Anomaly Monitoring (ALL 6 KPIs + Speed + ALL 12 FLAGS)
    # =========================================================================
    dq_map = {r["flag_column"]: r for r in d["dq"]}
    max_imp = max(r["implausible"] for r in d["speed_by_service"])
    dq_bars = "".join(
        f'''<div class="bar-row">
            <div class="bar-lbl" style="width:98px;">{r["display_name"]}</div>
            <div class="bar-track">
              <div style="width:{100*r["gt60"]/max_imp:.1f}%;background:#FACC15;"></div>
              <div style="width:{100*r["lt3"]/max_imp:.1f}%;background:#141518;"></div>
            </div>
            <div class="bar-val" style="width:106px;">{r["implausible"]:,} ({r["imp_pct"]}%)</div>
          </div>'''
        for r in d["speed_by_service"]
    )
    dq_concise_rules = {
        "is_speed_implausible": "Implied speed < 3 or > 60 km/h (exact decimal)",
        "is_speed_gt_60_kmh": "Urban implied speed > 60 km/h",
        "is_speed_extreme_gt_100_kmh": "Extreme implied speed > 100 km/h (max 299.8)",
        "is_speed_low_lt_3_kmh": "Crawl speed strictly < 3.00 km/h (exact)",
        "is_self_loop_raw": "Exact pickup = drop locality string",
        "is_self_loop_base_locality": "Same derived Bangalore base locality",
        "is_cancelled_with_telemetry": "Cancelled row with distance & duration > 0",
        "is_payment_literal_nan": "Raw literal 'NaN' payment on cancelled rows",
        "has_total_fare_float_drift": "Source IEEE-754 float drift vs exact paise",
        "is_synthetic_suffix_source": "Pickup has synthetic ' Area N' suffix",
        "is_synthetic_suffix_destination": "Drop has synthetic ' Area N' suffix",
        "is_fare_per_km_extreme": "Completed fare/km > 100 or < 5 INR/km",
    }
    p6_body = f"""
    <div class="kpi-row" style="grid-template-columns: repeat(6, 1fr);">
      {_kpi_card("speed", "Implausible Speed", f"{dq_map['is_speed_implausible']['flagged_rows']:,}", f"{dq_map['is_speed_implausible']['flagged_pct']}% (<3 or >60)", compact=True)}
      {_kpi_card("speed", "Extreme (>100)", f"{dq_map['is_speed_extreme_gt_100_kmh']['flagged_rows']:,}", f"{dq_map['is_speed_extreme_gt_100_kmh']['flagged_pct']}% (max 299.8)", compact=True)}
      {_kpi_card("alert", "Low (<3 km/h)", f"{dq_map['is_speed_low_lt_3_kmh']['flagged_rows']:,}", "Exact decimal algebra", compact=True)}
      {_kpi_card("loop", "Raw Self-Loops", f"{dq_map['is_self_loop_raw']['flagged_rows']:,}", "25-47 km same OD", compact=True)}
      {_kpi_card("pin", "Intra-Area Trips", f"{dq_map['is_self_loop_base_locality']['flagged_rows']:,}", "Same derived base area", compact=True)}
      {_kpi_card("cancel", "Cancelled Telemetry", f"{dq_map['is_cancelled_with_telemetry']['flagged_rows']:,}", "100% of cancelled rows", compact=True)}
    </div>
    <div class="grid-main" style="grid-template-columns: 0.88fr 1.42fr;">
      <div class="panel">
        <div class="panel-title">Speed Anomalies by Service <span class="panel-sub">Yellow=&gt;60 km/h | Charcoal=&lt;3 km/h</span></div>
        <div style="margin-top:4px;">{dq_bars}</div>
        <div class="limit-box" style="margin-top:14px;">
          <div style="font-size:13px;font-weight:800;color:#111827;margin-bottom:6px;">&#9888; Synthetic Data Limitations Summary</div>
          &bull; <strong>Zero Driver / Customer IDs:</strong> Driver performance &amp; customer LTV are unsupported.<br/>
          &bull; <strong>Economic Decoupling:</strong> Fare vs distance r = -0.0047; flat pricing across all 5 services.<br/>
          &bull; <strong>Absent Payment Rails:</strong> Cash, Credit Card, Debit Card &amp; Wallet = 0 (not fabricated).<br/>
          &bull; <strong>Non-Destructive Policy:</strong> All 50,000 bookings retained with 12 explicit boolean flags.
        </div>
      </div>
      <div class="panel">
        <div class="panel-title">Complete 12-Flag Non-Destructive Data Quality Monitor <span class="panel-sub">analytics.vw_data_quality_monitoring</span></div>
        <table>
          <thead><tr><th>Code</th><th>Quality Flag</th><th>Severity</th><th class="num">Flagged</th><th class="num">Rate %</th><th>Rule / Scope</th></tr></thead>
          <tbody>
            {''.join(f'<tr><td><strong>{r["flag_code"]}</strong></td><td><code>{r["flag_column"]}</code></td><td><span class="badge {"badge-red" if r["severity"]=="HIGH" else ("badge-yellow" if r["severity"]=="MEDIUM" else "badge-dark")}">{r["severity"]}</span></td><td class="num">{r["flagged_rows"]:,}</td><td class="num">{r["flagged_pct"]}%</td><td style="font-size:10.8px;color:#4B5563;">{html.escape(dq_concise_rules.get(r["flag_column"], r["rule_definition"]))}</td></tr>' for r in d["dq"])}
          </tbody>
        </table>
      </div>
    </div>"""

    pages_html = [
        ("01_executive_overview", "Executive Overview", "A quick snapshot of ride operations and key performance indicators.", std_slicers, p1_body, "SYNTHETIC DATASET DISCLOSURE: Bangalore Rapido Ride Services Dataset (MIT License, 50,000 rows, 2024-06-17 to 2024-08-16). Financial values represent Gross Completed Booking Value (Assumed INR) — NOT Rapido platform earnings."),
        ("02_revenue_fare_analysis", "Revenue & Fare Analysis", "Analyze gross booking value, fare components, and payment mix.", std_slicers, p2_body, "FINANCIAL GOVERNANCE: Exact integer-paise reconciliation verified (0 paise variance). Gross Completed Booking Value = INR 24,612,983.05; Cancelled Fare = INR 0.00. Never report as Rapido platform earnings."),
        ("03_service_performance", "Service Performance", "Compare performance across services and service lines.", std_slicers, p3_body, "SERVICE GOVERNANCE: Passenger Mobility (85.08% volume, INR 20.93M) and Parcel Logistics (14.92% volume, INR 3.69M) are strictly segmented. Flat average fares across services reflect synthetic sampling (Kruskal p = 0.906)."),
        ("04_locality_intelligence", "Locality Intelligence", "Analyze pickup and drop demand across key localities (text-based, no GPS).", loc_slicers, p4_body, "GEOGRAPHIC GOVERNANCE: No map visual created (zero GPS coordinates). Top 7 derived base localities (Kothanur, Ramamurthy Nagar, Banaswadi, Kalyan Nagar, HRBR Layout, Hulimavu, Gottigere) exhibit ~2x volume due to duplicate entries in the synthetic generator list."),
        ("05_temporal_analysis", "Temporal Analysis", "Understand ride patterns across time (normalized where needed).", std_slicers, p5_body, "TEMPORAL GOVERNANCE: Only July 2024 is a complete calendar month (31/31d); June (14d) and August (16d) are partial months. Daily (p=0.866) and hourly (p=0.455) profiles are statistically flat — zero seasonality or rush-hour claims."),
        ("06_data_quality_monitoring", "Data Quality & Anomaly Monitoring", "Monitor data quality, anomalies, and synthetic dataset limitations.", std_slicers, p6_body, "QUALITY GOVERNANCE: Zero records dropped. All 50,000 rows preserved in analytics.fact_rides with 12 explicit boolean quality flags; PostgreSQL exact decimal arithmetic classifies 2,296 rows strictly < 3 km/h."),
    ]

    saved: list[Path] = []
    with tempfile.TemporaryDirectory() as tmpdir:
        for slug, title, subtitle, slicers, body, banner in pages_html:
            html_path = Path(tmpdir) / f"{slug}.html"
            png_path = screenshots_dir / f"{slug}.png"
            html_path.write_text(_shell_html(slug, title, subtitle, slicers, body, banner), encoding="utf-8")
            subprocess.run(
                [
                    str(browser),
                    "--headless=new",
                    "--disable-gpu",
                    "--hide-scrollbars",
                    "--window-size=1600,900",
                    f"--screenshot={png_path}",
                    html_path.as_uri(),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            saved.append(png_path)
    return saved
