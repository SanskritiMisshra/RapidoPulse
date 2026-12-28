"""Deterministic Power BI Enhanced Report (PBIR) generator: ALL original Phase 4 outputs styled in the RapidoPulse Yellow & Charcoal Light-Canvas Reference UI."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from rapidopulse.config import PROJECT_ROOT

POWERBI_DIR = PROJECT_ROOT / "powerbi"
REPORT_DIR = POWERBI_DIR / "RapidoPulse.Report"
SEMANTIC_MODEL_DIR = POWERBI_DIR / "RapidoPulse.SemanticModel"

THEME_JSON: dict[str, Any] = {
    "name": "RapidoPulseBrandLight",
    "dataColors": [
        "#FACC15",
        "#141518",
        "#EAB308",
        "#374151",
        "#10B981",
        "#EF4444",
        "#F59E0B",
        "#6B7280",
    ],
    "background": "#F4F5F7",
    "foreground": "#111827",
    "foregroundNeutralSecondary": "#6B7280",
    "backgroundLight": "#FFFFFF",
    "backgroundNeutral": "#E5E7EB",
    "tableAccent": "#FACC15",
    "good": "#10B981",
    "neutral": "#FACC15",
    "bad": "#EF4444",
    "maximum": "#FACC15",
    "center": "#FDE047",
    "minimum": "#E5E7EB",
    "textClasses": {
        "callout": {"fontSize": 20, "fontFace": "Segoe UI Semibold", "color": "#111827"},
        "title": {"fontSize": 11, "fontFace": "Segoe UI Semibold", "color": "#111827"},
        "header": {"fontSize": 10, "fontFace": "Segoe UI Semibold", "color": "#111827"},
        "label": {"fontSize": 9, "fontFace": "Segoe UI", "color": "#6B7280"},
    },
    "visualStyles": {
        "*": {
            "*": {
                "background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
                "border": [{"show": True, "color": {"solid": {"color": "#E5E7EB"}}, "radius": 12}],
                "title": [{"show": True, "fontColor": {"solid": {"color": "#111827"}}, "fontSize": 11, "fontFamily": "Segoe UI Semibold"}],
                "visualTooltip": [{"type": "ReportPage", "section": "p08_kpi_tooltip"}],
            }
        },
        "page": {
            "*": {
                "background": [{"color": {"solid": {"color": "#F4F5F7"}}, "transparency": 0}],
                "outspace": [{"color": {"solid": {"color": "#E5E7EB"}}, "transparency": 0}],
            }
        },
    },
}


def _write_json(path: Path, data: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return path


def _col_ref(table: str, col: str) -> dict[str, Any]:
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col}}


def _meas_ref(measure_name: str, table: str = "_Measures") -> dict[str, Any]:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": table}}, "Property": measure_name}}


def _visual_card(vid: str, x: int, y: int, w: int, h: int, title: str, measure_name: str, z: int = 1000) -> dict[str, Any]:
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/1.5.0/schema.json",
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h},
        "visual": {
            "visualType": "card",
            "query": {
                "queryState": {
                    "Values": {"projections": [{"field": _meas_ref(measure_name), "queryRef": f"_Measures.{measure_name}"}]}
                }
            },
            "vcObjects": {
                "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "text": {"expr": {"Literal": {"Value": f"'{title}'"}}}}}],
            },
        },
    }


def _visual_slicer(vid: str, x: int, y: int, w: int, h: int, title: str, table: str, col: str, sync_group: str, z: int = 2000) -> dict[str, Any]:
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/1.5.0/schema.json",
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h},
        "visual": {
            "visualType": "slicer",
            "syncGroup": {"groupName": sync_group, "fieldChanges": True, "filterChanges": True},
            "query": {
                "queryState": {
                    "Values": {"projections": [{"field": _col_ref(table, col), "queryRef": f"{table}.{col}"}]}
                }
            },
            "vcObjects": {
                "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "text": {"expr": {"Literal": {"Value": f"'{title}'"}}}}}],
            },
        },
    }


def _visual_chart(
    vid: str,
    visual_type: str,
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    category: tuple[str, str],
    measures: list[str],
    series: tuple[str, str] | None = None,
    z: int = 1000,
) -> dict[str, Any]:
    qstate: dict[str, Any] = {
        "Category": {"projections": [{"field": _col_ref(category[0], category[1]), "queryRef": f"{category[0]}.{category[1]}"}]},
        "Y": {"projections": [{"field": _meas_ref(m), "queryRef": f"_Measures.{m}"} for m in measures]},
    }
    if series is not None:
        qstate["Series"] = {"projections": [{"field": _col_ref(series[0], series[1]), "queryRef": f"{series[0]}.{series[1]}"}]}
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/1.5.0/schema.json",
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h},
        "visual": {
            "visualType": visual_type,
            "query": {"queryState": qstate},
            "vcObjects": {
                "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "text": {"expr": {"Literal": {"Value": f"'{title}'"}}}}}],
            },
        },
    }


def _visual_table(
    vid: str,
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    columns: list[tuple[str, str]],
    measures: list[str],
    z: int = 1000,
) -> dict[str, Any]:
    projs = [{"field": _col_ref(t, c), "queryRef": f"{t}.{c}"} for t, c in columns] + [
        {"field": _meas_ref(m), "queryRef": f"_Measures.{m}"} for m in measures
    ]
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/1.5.0/schema.json",
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h},
        "visual": {
            "visualType": "tableEx",
            "query": {"queryState": {"Values": {"projections": projs}}},
            "vcObjects": {
                "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "text": {"expr": {"Literal": {"Value": f"'{title}'"}}}}}],
            },
        },
    }


def _visual_textbox(
    vid: str,
    x: int,
    y: int,
    w: int,
    h: int,
    text: str,
    color: str = "#111827",
    bg_color: str = "#FFFFFF",
    font_size: str = "10pt",
    z: int = 2500,
) -> dict[str, Any]:
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/1.5.0/schema.json",
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h},
        "visual": {
            "visualType": "textbox",
            "objects": {
                "general": [
                    {"properties": {"paragraphs": [{"textRuns": [{"value": text, "textStyle": {"color": color, "fontSize": font_size}}]}]}}
                ]
            },
            "vcObjects": {
                "background": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": bg_color}}}}],
            },
        },
    }


def _sidebar_visuals(prefix: str) -> list[dict[str, Any]]:
    """Left charcoal RapidoPulse sidebar (x=0..184, y=0..720, zero overlap)."""
    return [
        _visual_textbox(f"{prefix}_sb_brand", 0, 0, 184, 72, "rapidoPulse", color="#FACC15", bg_color="#141518", font_size="18pt", z=3000),
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/1.5.0/schema.json",
            "name": f"{prefix}_nav",
            "position": {"x": 0, "y": 72, "z": 3000, "width": 184, "height": 420},
            "visual": {
                "visualType": "pageNavigator",
                "objects": {
                    "pages": [{"properties": {"showHiddenPages": {"expr": {"Literal": {"Value": "false"}}}}}],
                    "layout": [{"properties": {"orientation": {"expr": {"Literal": {"Value": "1L"}}}}}],
                },
                "vcObjects": {
                    "background": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": "#141518"}}}}],
                },
            },
        },
        _visual_textbox(f"{prefix}_sb_footer", 0, 492, 184, 228, "Mobility Intelligence · Bangalore", color="#9CA3AF", bg_color="#141518", font_size="9pt", z=3000),
    ]


def _page_header_and_slicers(prefix: str, title: str, subtitle: str) -> list[dict[str, Any]]:
    """Header row (title + date pill) + global slicer bar (x=198..1266, total width 1068, zero overlap)."""
    return [
        _visual_textbox(f"{prefix}_hdr", 198, 12, 780, 48, f"{title} — {subtitle}", color="#111827", bg_color="#F4F5F7", font_size="13pt", z=2600),
        _visual_slicer(f"{prefix}_sl_date", 988, 12, 278, 48, "Date Window", "dim_date", "actual_date", "sync_date"),
        _visual_slicer(f"{prefix}_sl_line", 198, 66, 260, 42, "Service Line", "dim_service", "service_line", "sync_service_line"),
        _visual_slicer(f"{prefix}_sl_svc", 468, 66, 260, 42, "Service Category", "dim_service", "display_name", "sync_service"),
        _visual_slicer(f"{prefix}_sl_status", 738, 66, 260, 42, "Ride Status", "dim_ride_status", "display_status", "sync_status"),
        _visual_slicer(f"{prefix}_sl_pay", 1008, 66, 258, 42, "Payment Method", "dim_payment_method", "payment_method_clean", "sync_payment"),
    ]


def _visual_banner(vid: str, text: str) -> dict[str, Any]:
    return _visual_textbox(vid, 198, 676, 1068, 34, text, color="#374151", bg_color="#FEFCE8", font_size="8.5pt", z=2500)


def build_pbir_report(report_dir: Path = REPORT_DIR) -> dict[str, Any]:
    """Generate the complete PBIR 6-page + drillthrough + tooltip report preserving ALL Phase 4 outputs in the RapidoPulse brand reference UI."""
    legacy_theme = report_dir / "StaticResources" / "RegisteredResources" / "RapidoPulseDarkTheme.json"
    if legacy_theme.exists():
        legacy_theme.unlink()
    pages_root = report_dir / "definition" / "pages"
    if pages_root.exists():
        shutil.rmtree(pages_root)

    _write_json(
        report_dir / "definition.pbir",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
            "version": "4.0",
            "datasetReference": {"byPath": {"path": "../RapidoPulse.SemanticModel"}},
        },
    )
    _write_json(
        report_dir / "StaticResources" / "RegisteredResources" / "RapidoPulseBrandTheme.json",
        THEME_JSON,
    )
    _write_json(
        report_dir / "definition" / "version.json",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
            "version": "2.0.0",
        },
    )
    _write_json(
        report_dir / "definition" / "report.json",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/1.2.0/schema.json",
            "themeCollection": {
                "baseTheme": {"name": "CY24SU10", "reportVersionAtImport": "5.59", "type": "SharedResources"},
                "customTheme": {"name": "RapidoPulseBrandTheme.json", "reportVersionAtImport": "5.59", "type": "RegisteredResources"},
            },
            "settings": {
                "useStylableVisualContainerHeader": True,
                "defaultDrillFilterOtherVisuals": True,
                "exportDataMode": "AllowSummarized",
            },
        },
    )

    pages_spec: list[dict[str, Any]] = [
        # Page 1 — Executive Overview (ALL 7 KPIs + 3 Main Visuals preserved)
        {
            "id": "p01_executive_overview",
            "displayName": "Overview",
            "width": 1280,
            "height": 720,
            "visibility": "Visible",
            "visuals": [
                *_sidebar_visuals("p01"),
                *_page_header_and_slicers("p01", "Executive Overview", "A quick snapshot of ride operations and key performance indicators."),
                _visual_card("p01_kpi_total", 198, 116, 146, 82, "Total Rides", "Total Rides"),
                _visual_card("p01_kpi_comp", 351, 116, 146, 82, "Completed Rides", "Completed Rides"),
                _visual_card("p01_kpi_canc", 504, 116, 146, 82, "Cancelled Rides", "Cancelled Rides"),
                _visual_card("p01_kpi_crate", 657, 116, 146, 82, "Completion Rate", "Completion Rate"),
                _visual_card("p01_kpi_xrate", 810, 116, 146, 82, "Cancellation Rate", "Cancellation Rate"),
                _visual_card("p01_kpi_gmv", 963, 116, 152, 82, "Gross Completed Value", "Gross Completed Booking Value"),
                _visual_card("p01_kpi_avg", 1122, 116, 144, 82, "Avg Completed Fare", "Average Completed Fare"),
                _visual_chart("p01_ch_line_donut", "donutChart", 198, 208, 344, 458, "Passenger vs Parcel Gross Booking Value (Assumed INR)", ("dim_service", "service_line"), ["Gross Completed Booking Value"]),
                _visual_chart("p01_ch_svc_bar", "clusteredBarChart", 552, 208, 356, 458, "Bookings by Service Category (Completed vs Cancelled)", ("dim_service", "display_name"), ["Completed Rides", "Cancelled Rides"]),
                _visual_chart("p01_ch_daily_line", "lineChart", 918, 208, 348, 458, "Daily Ride Volume (61 Days — Total vs Completed)", ("dim_date", "actual_date"), ["Total Rides", "Completed Rides"]),
                _visual_banner("p01_banner", "SYNTHETIC DATASET DISCLOSURE: MIT-licensed synthetic Bangalore Rapido-themed data (50,000 rows, 2024-06-17 to 2024-08-16). Financial values represent Gross Completed Booking Value (Assumed INR) — NOT Rapido platform earnings."),
            ],
        },
        # Page 2 — Revenue & Fare Analysis (ALL 6 KPIs + Service Fare + Payment Rail + Service Reconciliation Table preserved)
        {
            "id": "p02_revenue_fare",
            "displayName": "Revenue & Fares",
            "width": 1280,
            "height": 720,
            "visibility": "Visible",
            "visuals": [
                *_sidebar_visuals("p02"),
                *_page_header_and_slicers("p02", "Revenue & Fare Analysis", "Analyze gross booking value, fare components, and payment mix."),
                _visual_card("p02_kpi_gcbv", 198, 116, 172, 82, "Gross Completed Value", "Gross Completed Booking Value"),
                _visual_card("p02_kpi_rec", 377, 116, 172, 82, "Total Recorded Fare", "Total Recorded Fare"),
                _visual_card("p02_kpi_base", 556, 116, 172, 82, "Base Ride Charge", "Base Ride Charge"),
                _visual_card("p02_kpi_misc", 735, 116, 172, 82, "Miscellaneous Charge", "Miscellaneous Charge"),
                _visual_card("p02_kpi_avg", 914, 116, 172, 82, "Average Completed Fare", "Average Completed Fare"),
                _visual_card("p02_kpi_canc_fare", 1093, 116, 173, 82, "Cancelled Recorded Fare", "Cancelled Recorded Fare"),
                _visual_chart("p02_ch_svc_fare", "clusteredBarChart", 198, 208, 526, 458, "Gross Completed Booking Value by Service Category (INR)", ("dim_service", "display_name"), ["Base Ride Charge", "Miscellaneous Charge"]),
                _visual_chart("p02_ch_pay_fare", "clusteredColumnChart", 734, 208, 532, 222, "Gross Completed Booking Value by Payment Rail (Cash/Card Absent)", ("dim_payment_method", "payment_method_clean"), ["Gross Completed Booking Value"]),
                _visual_table("p02_tbl_fare_summary", 734, 440, 532, 226, "Service-Level Fare Reconciliation Table (Exact Integer-Paise Basis)", [("dim_service", "display_name"), ("dim_service", "service_line")], ["Completed Rides", "Base Ride Charge", "Miscellaneous Charge", "Gross Completed Booking Value", "Average Completed Fare"]),
                _visual_banner("p02_banner", "FINANCIAL GOVERNANCE: Gross Completed Booking Value (INR 24,612,983.05) = Base Charge (95.44%) + Misc Charge (4.56%); Cancelled Fare = INR 0.00. Fares are decoupled from distance (r = -0.0047)."),
            ],
        },
        # Page 3 — Service Performance (ALL 5 KPIs + Volume + Rates + 12-Col Matrix preserved)
        {
            "id": "p03_service_performance",
            "displayName": "Service Performance",
            "width": 1280,
            "height": 720,
            "visibility": "Visible",
            "visuals": [
                *_sidebar_visuals("p03"),
                *_page_header_and_slicers("p03", "Service Performance", "Compare performance across services and service lines."),
                _visual_card("p03_kpi_pax_rides", 198, 116, 206, 82, "Passenger Mobility Rides", "Passenger Mobility Rides"),
                _visual_card("p03_kpi_pax_val", 413, 116, 206, 82, "Passenger Gross Value", "Passenger Gross Booking Value"),
                _visual_card("p03_kpi_prc_rides", 628, 116, 206, 82, "Parcel Logistics Rides", "Parcel Logistics Rides"),
                _visual_card("p03_kpi_prc_val", 843, 116, 206, 82, "Parcel Gross Value", "Parcel Gross Booking Value"),
                _visual_card("p03_kpi_avg_dist", 1058, 116, 208, 82, "Avg Completed Distance (km)", "Avg Completed Distance (km)"),
                _visual_chart("p03_ch_vol", "clusteredBarChart", 198, 208, 526, 222, "Service-Category Booking Volume (Completed vs Cancelled)", ("dim_service", "display_name"), ["Completed Rides", "Cancelled Rides"]),
                _visual_chart("p03_ch_rates", "clusteredColumnChart", 734, 208, 532, 222, "Completion Rate vs Cancellation Rate by Service (%)", ("dim_service", "display_name"), ["Completion Rate", "Cancellation Rate"]),
                _visual_table("p03_tbl_matrix", 198, 440, 1068, 226, "Service Performance Matrix (Passenger Mobility vs Parcel Logistics)", [("dim_service", "service_line"), ("dim_service", "display_name")], ["Total Rides", "Completed Rides", "Completion Rate", "Cancellation Rate", "Gross Completed Booking Value", "Gross Booking Value Share", "Average Completed Fare", "Avg Completed Distance (km)", "Avg Completed Duration (min)"]),
                _visual_banner("p03_banner", "SERVICE GOVERNANCE: Parcel Logistics (14.92% volume, 14.98% gross value) is explicitly segmented from Passenger Mobility. Flat fares (Kruskal p=0.906) and cancellation rates (chi2 p=0.306) reflect synthetic sampling."),
            ],
        },
        # Page 4 — Locality Intelligence (ALL 4 KPIs + Pickup vs Drop + Locality Matrix preserved; ZERO MAPS)
        {
            "id": "p04_locality_intelligence",
            "displayName": "Locality Intelligence",
            "width": 1280,
            "height": 720,
            "visibility": "Visible",
            "visuals": [
                *_sidebar_visuals("p04"),
                _visual_textbox("p04_hdr", 198, 12, 780, 48, "Locality Intelligence — Analyze pickup and drop demand across key localities (text-based, no GPS).", color="#111827", bg_color="#F4F5F7", font_size="13pt", z=2600),
                _visual_slicer("p04_sl_date", 988, 12, 278, 48, "Date Window", "dim_date", "actual_date", "sync_date"),
                _visual_slicer("p04_sl_loc", 198, 66, 260, 42, "Derived Base Locality", "dim_location", "derived_base_locality", "sync_locality"),
                _visual_slicer("p04_sl_dup", 468, 66, 260, 42, "Duplicate-Generator Flag", "dim_location", "is_duplicate_generator_base_locality", "sync_dup_loc"),
                _visual_slicer("p04_sl_line", 738, 66, 260, 42, "Service Line", "dim_service", "service_line", "sync_service_line"),
                _visual_slicer("p04_sl_status", 1008, 66, 258, 42, "Ride Status", "dim_ride_status", "display_status", "sync_status"),
                _visual_card("p04_kpi_pick", 198, 116, 260, 82, "Total Pickup Rides", "Pickup Rides"),
                _visual_card("p04_kpi_drop", 468, 116, 260, 82, "Total Drop Rides (USERELATIONSHIP)", "Drop Rides"),
                _visual_card("p04_kpi_dup", 738, 116, 260, 82, "Top-7 Duplicate-Generator Pickups", "Duplicate-Generator Locality Pickups"),
                _visual_card("p04_kpi_intra", 1008, 116, 258, 82, "Intra-Area Base-Locality Trips", "Intra-Area (Base Locality) Rides"),
                _visual_chart("p04_ch_pick_drop", "clusteredBarChart", 198, 208, 526, 458, "Pickup vs Drop Volume by Derived Base Locality (Top 14 — 7 Duplicate-Generator Areas Highlighted)", ("dim_location", "derived_base_locality"), ["Pickup Rides", "Drop Rides"]),
                _visual_table("p04_tbl_localities", 734, 208, 532, 458, "Derived Base Locality Matrix (Right-Click -> Locality Drillthrough; Top-7 & Bottom Localities)", [("dim_location", "derived_base_locality"), ("dim_location", "is_duplicate_generator_base_locality")], ["Pickup Rides", "Drop Rides", "Net Pickup vs Drop Flow", "Gross Completed Booking Value"]),
                _visual_banner("p04_banner", "GEOGRAPHIC GOVERNANCE (NO MAP VISUAL): Zero GPS coordinates exist. Top 7 derived base localities (Kothanur, Ramamurthy Nagar, Banaswadi, Kalyan Nagar, HRBR Layout, Hulimavu, Gottigere) carry ~2x volume due to synthetic generator duplicates."),
            ],
        },
        # Page 5 — Temporal Analysis (ALL 4 KPIs + ALL 4 Panels: Daily, Hourly, DOW, Monthly preserved)
        {
            "id": "p05_temporal_analysis",
            "displayName": "Temporal Analysis",
            "width": 1280,
            "height": 720,
            "visibility": "Visible",
            "visuals": [
                *_sidebar_visuals("p05"),
                *_page_header_and_slicers("p05", "Temporal Analysis", "Understand ride patterns across time (normalized where needed)."),
                _visual_card("p05_kpi_days", 198, 116, 260, 82, "Active Calendar Days", "Active Calendar Days"),
                _visual_card("p05_kpi_avg_day", 468, 116, 260, 82, "Avg Rides / Active Day", "Avg Rides per Active Day"),
                _visual_card("p05_kpi_gmv_day", 738, 116, 260, 82, "Avg Gross Value / Active Day", "Avg Gross Booking Value per Active Day"),
                _visual_card("p05_kpi_tot", 1008, 116, 258, 82, "Total Window Bookings", "Total Rides"),
                _visual_chart("p05_ch_daily", "lineChart", 198, 208, 526, 222, "Daily Ride Volume (2024-06-17 to 2024-08-16; Flat Uniform chi2 p=0.866)", ("dim_date", "actual_date"), ["Total Rides"]),
                _visual_chart("p05_ch_hourly", "clusteredColumnChart", 734, 208, 532, 222, "Hourly Ride Distribution (00-23; Statistically Flat chi2 p=0.455)", ("dim_time", "hour_bucket"), ["Total Rides"]),
                _visual_chart("p05_ch_dow", "clusteredColumnChart", 198, 440, 526, 226, "Normalized Weekday vs Weekend Avg Rides / Day (9-WD vs 8-WE Corrected)", ("dim_date", "day_name"), ["Avg Rides per Active Day"]),
                _visual_table("p05_tbl_month", 734, 440, 532, 226, "Monthly Comparison with Explicit Complete vs Partial Month Labels", [("dim_date", "year_month"), ("dim_date", "month_completeness_label")], ["Active Calendar Days", "Total Rides", "Avg Rides per Active Day", "Gross Completed Booking Value", "Avg Gross Booking Value per Active Day"]),
                _visual_banner("p05_banner", "TEMPORAL GOVERNANCE: Only July 2024 (31/31d) is complete; June (14/30d) and August (16/31d) are partial months. Daily & hourly distributions are statistically uniform — zero seasonality or rush-hour claims."),
            ],
        },
        # Page 6 — Data Quality & Anomaly Monitoring (ALL 6 KPIs + Speed by Service + 12-Flag Audit Matrix preserved)
        {
            "id": "p06_data_quality",
            "displayName": "Data Quality",
            "width": 1280,
            "height": 720,
            "visibility": "Visible",
            "visuals": [
                *_sidebar_visuals("p06"),
                *_page_header_and_slicers("p06", "Data Quality & Anomaly Monitoring", "Monitor data quality, anomalies, and synthetic dataset limitations."),
                _visual_card("p06_kpi_imp", 198, 116, 172, 82, "Implausible Speed (<3 or >60)", "Implausible Speed Rides"),
                _visual_card("p06_kpi_gt60", 377, 116, 172, 82, "Speed > 60 km/h", "Speed > 60 km/h Rides"),
                _visual_card("p06_kpi_gt100", 556, 116, 172, 82, "Extreme Speed (>100)", "Extreme Speed (>100 km/h) Rides"),
                _visual_card("p06_kpi_lt3", 735, 116, 172, 82, "Low Speed (<3 km/h)", "Low Speed (<3 km/h) Rides"),
                _visual_card("p06_kpi_loops", 914, 116, 172, 82, "Raw Self-Loops", "Raw Self-Loop Rides"),
                _visual_card("p06_kpi_canctel", 1093, 116, 173, 82, "Cancelled w/ Telemetry", "Cancelled Rides with Telemetry"),
                _visual_chart("p06_ch_svc_anom", "clusteredBarChart", 198, 208, 526, 458, "Speed Anomalies by Service Category (Non-Destructive Monitoring)", ("dim_service", "display_name"), ["Speed > 60 km/h Rides", "Extreme Speed (>100 km/h) Rides", "Low Speed (<3 km/h) Rides"]),
                _visual_table("p06_tbl_dq_summary", 734, 208, 532, 458, "Service-Level Quality Flag Audit Matrix (All 50,000 Rows Retained)", [("dim_service", "display_name"), ("dim_service", "service_line")], ["Total Rides", "Implausible Speed Rides", "Implausible Speed Rate", "Extreme Fare-per-km Rides", "Intra-Area (Base Locality) Rides", "Cancelled Rides with Telemetry"]),
                _visual_banner("p06_banner", "QUALITY GOVERNANCE: Zero rows dropped. All 50,000 rows preserved in analytics.fact_rides with 12 explicit boolean quality flags; PostgreSQL exact decimal arithmetic classifies 2,296 rows strictly < 3 km/h."),
            ],
        },
        # Page 7 — Locality Drillthrough Detail (Hidden)
        {
            "id": "p07_locality_drillthrough",
            "displayName": "Locality Detail (Drillthrough)",
            "width": 1280,
            "height": 720,
            "visibility": "HiddenInViewMode",
            "pageBinding": {
                "name": "drillthrough_locality",
                "type": "Drillthrough",
                "parameters": [
                    {"name": "param_base_locality", "boundFilter": "flt_base_locality", "fieldExpr": _col_ref("dim_location", "derived_base_locality")}
                ],
            },
            "visuals": [
                _visual_card("p07_kpi_pick", 20, 24, 300, 88, "Locality Pickup Rides", "Pickup Rides"),
                _visual_card("p07_kpi_drop", 332, 24, 300, 88, "Locality Drop Rides", "Drop Rides"),
                _visual_card("p07_kpi_gmv", 644, 24, 300, 88, "Locality Pickup Gross Value", "Gross Completed Booking Value"),
                _visual_card("p07_kpi_canc", 956, 24, 304, 88, "Locality Cancellation Rate", "Cancellation Rate"),
                _visual_table("p07_tbl_suffix", 20, 130, 1240, 530, "Raw Synthetic Locality Strings & Suffix Breakdown for Selected Base Locality", [("dim_location", "original_locality_name"), ("dim_location", "extracted_suffix"), ("dim_location", "is_synthetic_non_bangalore_suffix")], ["Pickup Rides", "Drop Rides", "Gross Completed Booking Value", "Avg Completed Distance (km)"]),
            ],
        },
        # Page 8 — KPI Definition Report-Page Tooltip (Hidden)
        {
            "id": "p08_kpi_tooltip",
            "displayName": "KPI Definitions Tooltip",
            "width": 360,
            "height": 220,
            "visibility": "HiddenInViewMode",
            "pageBinding": {"name": "tooltip_kpi", "type": "Tooltip"},
            "visuals": [
                _visual_card("p08_tt_rides", 12, 12, 164, 72, "Total Rides", "Total Rides"),
                _visual_card("p08_tt_gmv", 184, 12, 164, 72, "Gross Booking Value", "Gross Completed Booking Value"),
                _visual_card("p08_tt_comp", 12, 92, 164, 72, "Completion Rate", "Completion Rate"),
                _visual_card("p08_tt_imp", 184, 92, 164, 72, "Implausible Speed %", "Implausible Speed Rate"),
                _visual_textbox("p08_tt_note", 12, 172, 336, 36, "Gross Completed Booking Value (Assumed INR) — Synthetic Dataset.", color="#374151", bg_color="#FEFCE8", font_size="8.5pt", z=2500),
            ],
        },
    ]

    page_order = [p["id"] for p in pages_spec]
    _write_json(
        report_dir / "definition" / "pages" / "pages.json",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
            "pageOrder": page_order,
            "activePageName": page_order[0],
        },
    )

    total_visuals = 0
    for page in pages_spec:
        pdir = report_dir / "definition" / "pages" / page["id"]
        page_json: dict[str, Any] = {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/1.2.0/schema.json",
            "name": page["id"],
            "displayName": page["displayName"],
            "displayOption": "FitToPage",
            "height": page["height"],
            "width": page["width"],
            "visibility": page["visibility"],
        }
        if "pageBinding" in page:
            page_json["pageBinding"] = page["pageBinding"]
        _write_json(pdir / "page.json", page_json)

        for vis in page["visuals"]:
            _write_json(pdir / "visuals" / vis["name"] / "visual.json", vis)
            total_visuals += 1

    return {
        "report_dir": str(report_dir).replace("\\", "/"),
        "page_count": len(pages_spec),
        "visible_pages": [p["displayName"] for p in pages_spec if p["visibility"] == "Visible"],
        "support_pages": [p["displayName"] for p in pages_spec if p["visibility"] != "Visible"],
        "total_visuals": total_visuals,
    }
