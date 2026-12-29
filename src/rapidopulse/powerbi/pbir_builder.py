"""Native Power BI Enhanced Report (PBIR) generator for RapidoPulse Desktop 2.161.851.0 (Rapido Yellow & Black Light-Canvas Theme)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from rapidopulse.config import PROJECT_ROOT

POWERBI_DIR = PROJECT_ROOT / "powerbi"
REPORT_DIR = POWERBI_DIR / "RapidoPulse.Report"
SEMANTIC_MODEL_DIR = POWERBI_DIR / "RapidoPulse.SemanticModel"

_CARD_VISUAL_STYLE = {
    "background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
    "border": [{"show": True, "color": {"solid": {"color": "#E5E7EB"}}, "radius": 8}],
    "title": [{"show": True, "fontColor": {"solid": {"color": "#202124"}}, "fontSize": 10.5, "fontFamily": "Segoe UI Semibold"}],
    "visualTooltip": [{"type": "ReportPage", "section": "p08_kpi_tooltip"}],
}

# Exact Rapido-inspired colour system specified in Section 4
THEME_JSON: dict[str, Any] = {
    "name": "RapidoPulseNativeYellow",
    "dataColors": [
        "#FFD500",
        "#151515",
        "#FFC400",
        "#269B63",
        "#E05252",
        "#737373",
        "#202124",
        "#A3A3A3",
    ],
    "background": "#F5F6F8",
    "foreground": "#202124",
    "foregroundNeutralSecondary": "#737373",
    "backgroundLight": "#FFFFFF",
    "backgroundNeutral": "#E5E7EB",
    "tableAccent": "#FFD500",
    "good": "#269B63",
    "neutral": "#FFC400",
    "bad": "#E05252",
    "maximum": "#FFD500",
    "center": "#FFC400",
    "minimum": "#E5E7EB",
    "textClasses": {
        "callout": {"fontSize": 18, "fontFace": "Segoe UI Semibold", "color": "#202124"},
        "title": {"fontSize": 10.5, "fontFace": "Segoe UI Semibold", "color": "#202124"},
        "header": {"fontSize": 10, "fontFace": "Segoe UI Semibold", "color": "#202124"},
        "label": {"fontSize": 9, "fontFace": "Segoe UI", "color": "#737373"},
    },
    "visualStyles": {
        "card": {
            "*": {
                **_CARD_VISUAL_STYLE,
                "title": [{"show": True, "fontColor": {"solid": {"color": "#737373"}}, "fontSize": 9.5, "fontFamily": "Segoe UI Semibold", "alignment": "center"}],
                "categoryLabels": [{"show": False}],
                "labels": [{"color": {"solid": {"color": "#202124"}}, "fontSize": 16, "fontFamily": "Segoe UI Bold", "labelDisplayUnits": 1}],
            }
        },
        "slicer": {
            "*": {
                **_CARD_VISUAL_STYLE,
                "title": [{"show": True, "fontColor": {"solid": {"color": "#737373"}}, "fontSize": 8.5, "fontFamily": "Segoe UI Semibold"}],
                "header": [{"show": False}],
            }
        },
        "lineChart": {"*": {**_CARD_VISUAL_STYLE}},
        "clusteredBarChart": {"*": {**_CARD_VISUAL_STYLE}},
        "columnChart": {"*": {**_CARD_VISUAL_STYLE}},
        "clusteredColumnChart": {"*": {**_CARD_VISUAL_STYLE}},
        "donutChart": {"*": {**_CARD_VISUAL_STYLE}},
        "tableEx": {"*": {**_CARD_VISUAL_STYLE}},
        "pageNavigator": {
            "*": {
                "background": [{"show": True, "color": {"solid": {"color": "#151515"}}, "transparency": 0}],
                "border": [{"show": False}],
                "title": [{"show": False}],
                "outline": [{"show": False}],
                "shape": [{"tileShape": "roundedRectangle", "roundEdge": 6}],
                "fill": [
                    {"$id": "default", "show": True, "fillColor": {"solid": {"color": "#151515"}}, "transparency": 0},
                    {"$id": "hover", "show": True, "fillColor": {"solid": {"color": "#262626"}}, "transparency": 0},
                    {"$id": "selected", "show": True, "fillColor": {"solid": {"color": "#FFD500"}}, "transparency": 0},
                ],
                "text": [
                    {"$id": "default", "show": True, "fontColor": {"solid": {"color": "#FFFFFF"}}, "fontSize": 10, "fontFamily": "Segoe UI Semibold"},
                    {"$id": "hover", "show": True, "fontColor": {"solid": {"color": "#FFD500"}}, "fontSize": 10, "fontFamily": "Segoe UI Semibold"},
                    {"$id": "selected", "show": True, "fontColor": {"solid": {"color": "#151515"}}, "fontSize": 10, "fontFamily": "Segoe UI Bold", "bold": True},
                ],
            }
        },
        "page": {
            "*": {
                "background": [{"color": {"solid": {"color": "#F5F6F8"}}, "transparency": 0}],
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


def _title_vco(title: str, font_size: str = "10.5D", color: str = "#202124") -> dict[str, Any]:
    return {
        "title": [
            {
                "properties": {
                    "show": {"expr": {"Literal": {"Value": "true"}}},
                    "text": {"expr": {"Literal": {"Value": f"'{title}'"}}},
                    "fontSize": {"expr": {"Literal": {"Value": font_size}}},
                    "fontColor": {"solid": {"color": color}},
                }
            }
        ]
    }


def _visual_card(
    vid: str,
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    measure_name: str,
    z: int = 1000,
    font_size: str = "16D",
) -> dict[str, Any]:
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/1.5.0/schema.json",
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z},
        "visual": {
            "visualType": "card",
            "query": {
                "queryState": {
                    "Values": {"projections": [{"field": _meas_ref(measure_name), "queryRef": f"_Measures.{measure_name}"}]}
                }
            },
            "objects": {
                "categoryLabels": [{"properties": {"show": {"expr": {"Literal": {"Value": "false"}}}}}],
                "labels": [
                    {
                        "properties": {
                            "labelDisplayUnits": {"expr": {"Literal": {"Value": "1D"}}},
                            "fontSize": {"expr": {"Literal": {"Value": font_size}}},
                        }
                    }
                ],
            },
            "visualContainerObjects": _title_vco(title, font_size="9.5D", color="#737373"),
            "drillFilterOtherVisuals": True,
        },
    }


def _visual_slicer(
    vid: str,
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    table: str,
    col: str,
    sync_group: str,
    z: int = 2000,
    mode: str = "Dropdown",
) -> dict[str, Any]:
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/1.5.0/schema.json",
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z},
        "visual": {
            "visualType": "slicer",
            "syncGroup": {"groupName": sync_group, "fieldChanges": True, "filterChanges": True},
            "query": {
                "queryState": {
                    "Values": {"projections": [{"field": _col_ref(table, col), "queryRef": f"{table}.{col}"}]}
                }
            },
            "objects": {
                "data": [{"properties": {"mode": {"expr": {"Literal": {"Value": f"'{mode}'"}}}}}],
                "header": [{"properties": {"show": {"expr": {"Literal": {"Value": "false"}}}}}],
            },
            "visualContainerObjects": _title_vco(title, font_size="8.5D", color="#737373"),
            "drillFilterOtherVisuals": True,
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
    filter_config: dict[str, Any] | None = None,
    show_labels: bool = True,
) -> dict[str, Any]:
    qstate: dict[str, Any] = {
        "Category": {"projections": [{"field": _col_ref(category[0], category[1]), "queryRef": f"{category[0]}.{category[1]}"}]},
        "Y": {"projections": [{"field": _meas_ref(m), "queryRef": f"_Measures.{m}"} for m in measures]},
    }
    if series is not None:
        qstate["Series"] = {"projections": [{"field": _col_ref(series[0], series[1]), "queryRef": f"{series[0]}.{series[1]}"}]}

    objects: dict[str, Any] = {}
    if visual_type == "donutChart":
        objects["legend"] = [
            {
                "properties": {
                    "show": {"expr": {"Literal": {"Value": "true"}}},
                    "position": {"expr": {"Literal": {"Value": "'Bottom'"}}},
                    "showTitle": {"expr": {"Literal": {"Value": "false"}}},
                }
            }
        ]
    else:
        objects["categoryAxis"] = [{"properties": {"showAxisTitle": {"expr": {"Literal": {"Value": "false"}}}}}]
        objects["valueAxis"] = [{"properties": {"showAxisTitle": {"expr": {"Literal": {"Value": "false"}}}}}]
        if len(measures) > 1 or series is not None:
            objects["legend"] = [
                {
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "position": {"expr": {"Literal": {"Value": "'Top'"}}},
                        "showTitle": {"expr": {"Literal": {"Value": "false"}}},
                    }
                }
            ]
        if show_labels and visual_type != "lineChart":
            objects["labels"] = [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}}}]

    node: dict[str, Any] = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/1.5.0/schema.json",
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z},
        "visual": {
            "visualType": visual_type,
            "query": {"queryState": qstate},
            "objects": objects,
            "visualContainerObjects": _title_vco(title),
            "drillFilterOtherVisuals": True,
        },
    }
    if filter_config is not None:
        node["filterConfig"] = filter_config
    return node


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
    filter_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    projs = [{"field": _col_ref(t, c), "queryRef": f"{t}.{c}"} for t, c in columns] + [
        {"field": _meas_ref(m), "queryRef": f"_Measures.{m}"} for m in measures
    ]
    node: dict[str, Any] = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/1.5.0/schema.json",
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z},
        "visual": {
            "visualType": "tableEx",
            "query": {"queryState": {"Values": {"projections": projs}}},
            "visualContainerObjects": _title_vco(title),
            "drillFilterOtherVisuals": True,
        },
    }
    if filter_config is not None:
        node["filterConfig"] = filter_config
    return node


def _visual_textbox(
    vid: str,
    x: int,
    y: int,
    w: int,
    h: int,
    text: str,
    color: str = "#202124",
    bg_color: str = "#FFFFFF",
    font_size: str = "10pt",
    bold: bool = False,
    z: int = 2500,
) -> dict[str, Any]:
    style: dict[str, Any] = {"color": color, "fontSize": font_size}
    if bold:
        style["fontWeight"] = "bold"
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/1.5.0/schema.json",
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z},
        "visual": {
            "visualType": "textbox",
            "objects": {
                "general": [
                    {"properties": {"paragraphs": [{"textRuns": [{"value": text, "textStyle": style}]}]}}
                ]
            },
            "visualContainerObjects": {
                "background": [
                    {
                        "properties": {
                            "show": {"expr": {"Literal": {"Value": "true"}}},
                            "color": {"solid": {"color": bg_color}},
                            "transparency": {"expr": {"Literal": {"Value": "0D"}}},
                        }
                    }
                ],
                "border": [{"properties": {"show": {"expr": {"Literal": {"Value": "false"}}}}}],
                "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "false"}}}}}],
            },
            "drillFilterOtherVisuals": True,
        },
    }


def _sidebar_visuals(prefix: str) -> list[dict[str, Any]]:
    """Left black (#151515) RapidoPulse sidebar with vertical pageNavigator (x=0..180, y=0..720, zero overlap)."""
    return [
        _visual_textbox(f"{prefix}_sb_brand", 0, 0, 180, 66, "rapidoPulse", color="#FFD500", bg_color="#151515", font_size="18pt", bold=True, z=3000),
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/1.5.0/schema.json",
            "name": f"{prefix}_nav",
            "position": {"x": 0, "y": 66, "z": 3000, "width": 180, "height": 420, "tabOrder": 3001},
            "visual": {
                "visualType": "pageNavigator",
                "objects": {
                    "pages": [{"properties": {"showHiddenPages": {"expr": {"Literal": {"Value": "false"}}}}}],
                    "layout": [{"properties": {"orientation": {"expr": {"Literal": {"Value": "1L"}}}}}],
                },
                "visualContainerObjects": {
                    "background": [
                        {
                            "properties": {
                                "show": {"expr": {"Literal": {"Value": "true"}}},
                                "color": {"solid": {"color": "#151515"}},
                                "transparency": {"expr": {"Literal": {"Value": "0D"}}},
                            }
                        }
                    ],
                    "border": [{"properties": {"show": {"expr": {"Literal": {"Value": "false"}}}}}],
                    "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "false"}}}}}],
                },
                "drillFilterOtherVisuals": True,
            },
        },
        _visual_textbox(f"{prefix}_sb_footer", 0, 486, 180, 234, "Mobility Intelligence\nBangalore Operations\nPostgreSQL · analytics\nRole: rapidopulse_bi_ro", color="#A3A3A3", bg_color="#151515", font_size="8.5pt", z=3002),
    ]


def _visual_header_box(vid: str, x: int, y: int, w: int, h: int, title: str, subtitle: str, z: int = 2600) -> dict[str, Any]:
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/1.5.0/schema.json",
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z},
        "visual": {
            "visualType": "textbox",
            "objects": {
                "general": [
                    {
                        "properties": {
                            "paragraphs": [
                                {"textRuns": [{"value": title, "textStyle": {"color": "#202124", "fontSize": "12pt", "fontWeight": "bold"}}]},
                                {"textRuns": [{"value": subtitle, "textStyle": {"color": "#737373", "fontSize": "8.5pt"}}]},
                            ]
                        }
                    }
                ]
            },
            "visualContainerObjects": {
                "background": [
                    {
                        "properties": {
                            "show": {"expr": {"Literal": {"Value": "true"}}},
                            "color": {"solid": {"color": "#F5F6F8"}},
                            "transparency": {"expr": {"Literal": {"Value": "0D"}}},
                        }
                    }
                ],
                "border": [{"properties": {"show": {"expr": {"Literal": {"Value": "false"}}}}}],
                "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "false"}}}}}],
            },
            "drillFilterOtherVisuals": True,
        },
    }


def _page_header_and_slicers(prefix: str, title: str, subtitle: str) -> list[dict[str, Any]]:
    """Consistent header with page title, subtitle, Date Dropdown slicer, and Dropdown slicers (x=194..1268)."""
    return [
        _visual_header_box(f"{prefix}_hdr", 194, 6, 760, 52, title, subtitle, z=2600),
        _visual_slicer(f"{prefix}_sl_date", 964, 8, 304, 48, "Date Range", "dim_date", "actual_date", "sync_date", z=2601, mode="Dropdown"),
        _visual_slicer(f"{prefix}_sl_line", 194, 64, 260, 46, "Service Line", "dim_service", "service_line", "sync_service_line", z=2602, mode="Dropdown"),
        _visual_slicer(f"{prefix}_sl_svc", 464, 64, 260, 46, "Service Category", "dim_service", "display_name", "sync_service", z=2603, mode="Dropdown"),
        _visual_slicer(f"{prefix}_sl_status", 734, 64, 260, 46, "Ride Status", "dim_ride_status", "display_status", "sync_status", z=2604, mode="Dropdown"),
        _visual_slicer(f"{prefix}_sl_pay", 1004, 64, 264, 46, "Payment Method", "dim_payment_method", "payment_method_clean", "sync_payment", z=2605, mode="Dropdown"),
    ]


def _visual_banner(vid: str, text: str) -> dict[str, Any]:
    return _visual_textbox(vid, 194, 678, 1074, 34, text, color="#202124", bg_color="#FFFBEB", font_size="8pt", z=2500)


def _bool_filter(name: str, table: str, col: str, val: bool = True) -> dict[str, Any]:
    return {
        "filters": [
            {
                "name": name,
                "field": _col_ref(table, col),
                "type": "Categorical",
                "filter": {
                    "Version": 2,
                    "From": [{"Name": "t", "Entity": table, "Type": 0}],
                    "Where": [
                        {
                            "Condition": {
                                "In": {
                                    "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": col}}],
                                    "Values": [[{"Literal": {"Value": "true" if val else "false"}}]],
                                }
                            }
                        }
                    ],
                },
            }
        ]
    }


def _topn_filter(name: str, table: str, col: str, measure: str, n: int = 10) -> dict[str, Any]:
    return {
        "filters": [
            {
                "name": name,
                "field": _col_ref(table, col),
                "type": "TopN",
                "filter": {
                    "Version": 2,
                    "From": [
                        {"Name": "subquery", "Expression": {"Subquery": {"Query": {"Version": 2, "From": [{"Name": "d", "Entity": table, "Type": 0}, {"Name": "m", "Entity": "_Measures", "Type": 0}], "Select": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": col}, "Name": "field"}], "OrderBy": [{"Direction": 2, "Expression": {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": measure}}}], "Top": n}}}, "Type": 2},
                        {"Name": "d", "Entity": table, "Type": 0},
                    ],
                    "Where": [
                        {
                            "Condition": {
                                "In": {
                                    "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": col}}],
                                    "Table": {"SourceRef": {"Source": "subquery"}},
                                }
                            }
                        }
                    ],
                },
            }
        ]
    }


def build_pbir_report(report_dir: Path = REPORT_DIR) -> dict[str, Any]:
    """Generate the complete native PBIR 6-page + Drillthrough + Tooltip report for Power BI Desktop 2.161.851.0."""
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
            "layoutOptimization": "None",
            "resourcePackages": [
                {
                    "name": "SharedResources",
                    "type": "SharedResources",
                    "items": [{"name": "CY24SU10", "path": "BaseThemes/CY24SU10.json", "type": "BaseTheme"}],
                },
                {
                    "name": "RegisteredResources",
                    "type": "RegisteredResources",
                    "items": [{"name": "RapidoPulseBrandTheme.json", "path": "RapidoPulseBrandTheme.json", "type": "CustomTheme"}],
                },
            ],
            "settings": {
                "useStylableVisualContainerHeader": True,
                "defaultDrillFilterOtherVisuals": True,
                "exportDataMode": "AllowSummarized",
            },
        },
    )

    disclaimer = "RapidoPulse uses a simulated Rapido-style dataset for independent analytical and educational purposes. It does not represent actual Rapido operational data."
    completed_only_flt = _bool_filter("flt_completed_only", "fact_rides", "is_completed", True)
    dup_loc_flt = _bool_filter("flt_dup_loc", "dim_location", "is_duplicate_generator_base_locality", True)

    pages_spec: list[dict[str, Any]] = [
        # PAGE 1 — Executive Overview (6 KPIs + 5 Visuals matching Section 5)
        {
            "id": "p01_executive_overview",
            "displayName": "Overview",
            "width": 1280,
            "height": 720,
            "hidden": False,
            "visuals": [
                *_sidebar_visuals("p01"),
                *_page_header_and_slicers("p01", "Executive Overview", "Immediate overview of ride operations (Assumed INR)."),
                _visual_card("p01_kpi_total", 194, 118, 162, 76, "Total Rides", "Total Rides", 1001, "16D"),
                _visual_card("p01_kpi_comp", 364, 118, 162, 76, "Completed Rides", "Completed Rides", 1002, "16D"),
                _visual_card("p01_kpi_canc", 534, 118, 152, 76, "Cancelled Rides", "Cancelled Rides", 1003, "16D"),
                _visual_card("p01_kpi_crate", 694, 118, 158, 76, "Completion Rate", "Completion Rate", 1004, "16D"),
                _visual_card("p01_kpi_xrate", 860, 118, 158, 76, "Cancellation Rate", "Cancellation Rate", 1005, "16D"),
                _visual_card("p01_kpi_gmv", 1026, 118, 242, 76, "Gross Booking Value (Assumed INR)", "Gross Completed Booking Value", 1006, "14D"),
                _visual_chart("p01_ch_daily_trend", "lineChart", 194, 204, 530, 228, "Daily Ride Trend (Total vs Completed)", ("dim_date", "actual_date"), ["Total Rides", "Completed Rides"], z=1010, show_labels=False),
                _visual_chart("p01_ch_status_donut", "donutChart", 734, 204, 262, 228, "Completed vs Cancelled", ("dim_ride_status", "display_status"), ["Total Rides"], z=1011),
                _visual_chart("p01_ch_line_donut", "donutChart", 1006, 204, 262, 228, "Passenger vs Parcel Split", ("dim_service", "service_line"), ["Total Rides"], z=1012),
                _visual_chart("p01_ch_svc_bar", "clusteredBarChart", 194, 442, 530, 228, "Bookings by Service Category", ("dim_service", "display_name"), ["Total Rides"], z=1013),
                _visual_chart("p01_ch_pay_bar", "clusteredBarChart", 734, 442, 534, 228, "Payment Method Distribution (Completed Rides — Cash/Card Absent)", ("dim_payment_method", "payment_method_clean"), ["Completed Rides"], z=1014, filter_config=completed_only_flt),
                _visual_banner("p01_banner", disclaimer),
            ],
        },
        # PAGE 2 — Revenue & Fare Analysis (4 KPIs + 6 Visuals matching Section 5)
        {
            "id": "p02_revenue_fare",
            "displayName": "Revenue & Fares",
            "width": 1280,
            "height": 720,
            "hidden": False,
            "visuals": [
                *_sidebar_visuals("p02"),
                *_page_header_and_slicers("p02", "Revenue & Fare Analysis", "Recorded fare composition and payment mix (Assumed INR, completed rides only)."),
                _visual_card("p02_kpi_gcbv", 194, 118, 262, 76, "Gross Completed Value (Assumed INR)", "Gross Completed Booking Value", 1001, "15D"),
                _visual_card("p02_kpi_base", 464, 118, 262, 76, "Base Ride Charge (Assumed INR)", "Base Ride Charge", 1002, "15D"),
                _visual_card("p02_kpi_misc", 734, 118, 262, 76, "Miscellaneous Charge (Assumed INR)", "Miscellaneous Charge", 1003, "15D"),
                _visual_card("p02_kpi_avg", 1004, 118, 264, 76, "Average Completed Fare (Assumed INR)", "Average Completed Fare", 1004, "16D"),
                _visual_chart("p02_ch_daily_gbv", "lineChart", 194, 204, 352, 228, "Daily Gross Completed Value (Assumed INR)", ("dim_date", "actual_date"), ["Gross Completed Booking Value"], z=1010, show_labels=False),
                _visual_chart("p02_ch_base_misc", "columnChart", 555, 204, 352, 228, "Base vs Miscellaneous Charge by Service", ("dim_service", "display_name"), ["Base Ride Charge", "Miscellaneous Charge"], z=1011, show_labels=False),
                _visual_chart("p02_ch_avg_svc", "clusteredBarChart", 916, 204, 352, 228, "Avg Completed Fare by Service (Assumed INR)", ("dim_service", "display_name"), ["Average Completed Fare"], z=1012),
                _visual_chart("p02_ch_pay_mix", "clusteredBarChart", 194, 442, 352, 228, "Payment Method Gross Value (Assumed INR)", ("dim_payment_method", "payment_method_clean"), ["Gross Completed Booking Value"], z=1013, filter_config=completed_only_flt),
                _visual_chart("p02_ch_fare_dist", "clusteredColumnChart", 555, 442, 352, 228, "Fare Distribution (Completed Rides by Band)", ("fact_rides", "fare_band"), ["Completed Rides"], z=1014, filter_config=completed_only_flt),
                _visual_chart("p02_ch_line_fin", "donutChart", 916, 442, 352, 228, "Service Line Financial Contribution", ("dim_service", "service_line"), ["Gross Completed Booking Value"], z=1015),
                _visual_banner("p02_banner", "Assumed INR Gross Completed Booking Value only (Cancelled = ₹0.00). Simulated Rapido-style dataset — does not represent actual Rapido data."),
            ],
        },
        # PAGE 3 — Service Performance (4 KPIs + 7 Visuals matching Section 5)
        {
            "id": "p03_service_performance",
            "displayName": "Service Performance",
            "width": 1280,
            "height": 720,
            "hidden": False,
            "visuals": [
                *_sidebar_visuals("p03"),
                *_page_header_and_slicers("p03", "Service Performance", "Compare service categories and Passenger Mobility vs Parcel Logistics."),
                _visual_card("p03_kpi_pax", 194, 118, 262, 76, "Passenger Mobility Bookings", "Passenger Mobility Rides", 1001, "16D"),
                _visual_card("p03_kpi_prc", 464, 118, 262, 76, "Parcel Logistics Bookings", "Parcel Logistics Rides", 1002, "16D"),
                _visual_card("p03_kpi_pax_sh", 734, 118, 262, 76, "Passenger Mobility Share", "Passenger Mobility Share", 1003, "16D"),
                _visual_card("p03_kpi_prc_sh", 1004, 118, 264, 76, "Parcel Logistics Share", "Parcel Logistics Share", 1004, "16D"),
                _visual_chart("p03_ch_vol", "clusteredBarChart", 194, 204, 262, 228, "Booking Volume by Service", ("dim_service", "display_name"), ["Total Rides"], z=1010),
                _visual_chart("p03_ch_comp", "clusteredColumnChart", 464, 204, 262, 228, "Completion Rate by Service", ("dim_service", "display_name"), ["Completion Rate"], z=1011),
                _visual_chart("p03_ch_canc", "clusteredColumnChart", 734, 204, 262, 228, "Cancellation Rate by Service", ("dim_service", "display_name"), ["Cancellation Rate"], z=1012),
                _visual_chart("p03_ch_line_donut", "donutChart", 1004, 204, 264, 228, "Service Line Contribution", ("dim_service", "service_line"), ["Total Rides"], z=1013),
                _visual_chart("p03_ch_fare", "clusteredBarChart", 194, 442, 352, 228, "Avg Completed Fare by Service (Assumed INR)", ("dim_service", "display_name"), ["Average Completed Fare"], z=1014),
                _visual_chart("p03_ch_dist", "clusteredBarChart", 555, 442, 352, 228, "Avg Completed Distance by Service (km)", ("dim_service", "display_name"), ["Avg Completed Distance (km)"], z=1015),
                _visual_chart("p03_ch_dur", "clusteredBarChart", 916, 442, 352, 228, "Avg Completed Duration by Service (min)", ("dim_service", "display_name"), ["Avg Completed Duration (min)"], z=1016),
                _visual_banner("p03_banner", disclaimer),
            ],
        },
        # PAGE 4 — Locality Intelligence (3 KPIs + 5 Visuals matching Section 5; ZERO MAPS)
        {
            "id": "p04_locality_intelligence",
            "displayName": "Locality Intelligence",
            "width": 1280,
            "height": 720,
            "hidden": False,
            "visuals": [
                *_sidebar_visuals("p04"),
                _visual_header_box("p04_hdr", 194, 6, 760, 52, "Locality Intelligence", "Text-based pickup and drop locality patterns (zero GPS coordinates).", z=2600),
                _visual_slicer("p04_sl_date", 964, 8, 304, 48, "Date Range", "dim_date", "actual_date", "sync_date", z=2601, mode="Dropdown"),
                _visual_slicer("p04_sl_loc", 194, 64, 260, 46, "Base Locality", "dim_location", "derived_base_locality", "sync_locality", z=2602, mode="Dropdown"),
                _visual_slicer("p04_sl_dup", 464, 64, 260, 46, "Duplicate-Generator Flag", "dim_location", "is_duplicate_generator_base_locality", "sync_dup_loc", z=2603, mode="Dropdown"),
                _visual_slicer("p04_sl_line", 734, 64, 260, 46, "Service Line", "dim_service", "service_line", "sync_service_line", z=2604, mode="Dropdown"),
                _visual_slicer("p04_sl_status", 1004, 64, 264, 46, "Ride Status", "dim_ride_status", "display_status", "sync_status", z=2605, mode="Dropdown"),
                _visual_card("p04_kpi_base", 194, 118, 352, 76, "Derived Base Localities", "Derived Base Localities", 1001, "16D"),
                _visual_card("p04_kpi_routes", 555, 118, 352, 76, "Unique Routes", "Unique Routes", 1002, "16D"),
                _visual_card("p04_kpi_dup", 916, 118, 352, 76, "Duplicate-Generator Localities", "Duplicate-Generator Localities", 1003, "16D"),
                _visual_chart("p04_ch_top_pickup", "clusteredBarChart", 194, 204, 352, 228, "Top 10 Pickup Localities (Right-Click -> Drillthrough)", ("dim_location", "derived_base_locality"), ["Pickup Rides"], z=1010, filter_config=_topn_filter("flt_top10_pk", "dim_location", "derived_base_locality", "Pickup Rides", 10)),
                _visual_chart("p04_ch_top_drop", "clusteredBarChart", 555, 204, 352, 228, "Top 10 Drop Localities (USERELATIONSHIP)", ("dim_location", "derived_base_locality"), ["Drop Rides"], z=1011, filter_config=_topn_filter("flt_top10_dr", "dim_location", "derived_base_locality", "Drop Rides", 10)),
                _visual_chart("p04_ch_dist", "clusteredColumnChart", 916, 204, 352, 228, "Normal vs 7 Artifact Localities (Pickup & Drop)", ("dim_location", "is_duplicate_generator_base_locality"), ["Pickup Rides", "Drop Rides"], z=1012),
                _visual_table("p04_tbl_compare", 194, 442, 530, 228, "Pickup vs Drop Volume Comparison (Separate Metrics)", [("dim_location", "derived_base_locality")], ["Pickup Rides", "Drop Rides", "Net Pickup vs Drop Flow"], z=1013),
                _visual_table("p04_tbl_dup", 734, 442, 534, 228, "7 Duplicate-Generator Localities (~2x Synthetic Artifact)", [("dim_location", "derived_base_locality")], ["Pickup Rides", "Drop Rides", "Gross Completed Booking Value"], z=1014, filter_config=dup_loc_flt),
                _visual_banner("p04_banner", "Text-derived localities only (zero GPS / no map). 7 localities appear ~2x due to synthetic generator duplicates. Simulated dataset."),
            ],
        },
        # PAGE 5 — Temporal Analysis (4 KPIs + 5 Visuals matching Section 5)
        {
            "id": "p05_temporal_analysis",
            "displayName": "Temporal Analysis",
            "width": 1280,
            "height": 720,
            "hidden": False,
            "visuals": [
                *_sidebar_visuals("p05"),
                *_page_header_and_slicers("p05", "Temporal Analysis", "Booking distribution over time with partial-month and weekday/weekend normalization."),
                _visual_card("p05_kpi_days", 194, 118, 262, 76, "Active Dates", "Active Calendar Days", 1001, "16D"),
                _visual_card("p05_kpi_avg", 464, 118, 262, 76, "Average Rides per Day", "Avg Rides per Active Day", 1002, "16D"),
                _visual_card("p05_kpi_wd", 734, 118, 262, 76, "Avg Weekday Rides / Day", "Avg Weekday Rides per Day", 1003, "16D"),
                _visual_card("p05_kpi_we", 1004, 118, 264, 76, "Avg Weekend Rides / Day", "Avg Weekend Rides per Day", 1004, "16D"),
                _visual_chart("p05_ch_daily", "lineChart", 194, 204, 530, 228, "Daily Ride Trend (61 Continuous Days — Flat Uniform)", ("dim_date", "actual_date"), ["Total Rides"], z=1010, show_labels=False),
                _visual_chart("p05_ch_hourly", "clusteredColumnChart", 734, 204, 534, 228, "Hourly Ride Distribution (00–23 — No Rush Hour)", ("dim_time", "hour_bucket"), ["Total Rides"], z=1011, show_labels=False),
                _visual_chart("p05_ch_dow", "clusteredBarChart", 194, 442, 290, 228, "Day-of-Week Distribution (Raw Bookings)", ("dim_date", "day_name"), ["Total Rides"], z=1012),
                _visual_chart("p05_ch_wd_we", "clusteredColumnChart", 494, 442, 270, 228, "Weekday vs Weekend Avg / Day", ("dim_date", "is_weekend"), ["Avg Rides per Active Day"], z=1013),
                _visual_table("p05_tbl_month", 774, 442, 494, 228, "Monthly Coverage (Jun 14d, Jul 31d, Aug 16d)", [("dim_date", "year_month"), ("dim_date", "month_completeness_label")], ["Active Calendar Days", "Total Rides", "Avg Rides per Active Day"], z=1014),
                _visual_banner("p05_banner", "June (14d) & August (16d) are partial; only July (31d) is complete. No seasonality or rush-hour claims. Simulated Rapido-style dataset."),
            ],
        },
        # PAGE 6 — Data Quality & Anomaly Monitoring (5 KPIs + 7 Visuals matching Section 5)
        {
            "id": "p06_data_quality",
            "displayName": "Data Quality",
            "width": 1280,
            "height": 720,
            "hidden": False,
            "visuals": [
                *_sidebar_visuals("p06"),
                *_page_header_and_slicers("p06", "Data Quality & Anomaly Monitoring", "Governance, all 12 quality flags preserved non-destructively, and synthetic limitations."),
                _visual_card("p06_kpi_total", 194, 118, 208, 76, "Total Records", "Total Rides", 1001, "16D"),
                _visual_card("p06_kpi_dup", 410, 118, 208, 76, "Duplicate Ride IDs", "Duplicate Ride IDs", 1002, "16D"),
                _visual_card("p06_kpi_canc", 626, 118, 208, 76, "Cancelled Rides", "Cancelled Rides", 1003, "16D"),
                _visual_card("p06_kpi_gt60", 842, 118, 208, 76, "Speed Above 60 km/h", "Speed > 60 km/h Rides", 1004, "16D"),
                _visual_card("p06_kpi_gt100", 1058, 118, 210, 76, "Speed Above 100 km/h", "Extreme Speed (>100 km/h) Rides", 1005, "16D"),
                _visual_table("p06_tbl_flags", 194, 204, 530, 228, "Quality Flag Summary by Service (2,296 Exact <3 km/h)", [("dim_service", "display_name")], ["Implausible Speed Rides", "Speed > 60 km/h Rides", "Extreme Speed (>100 km/h) Rides", "Low Speed (<3 km/h) Rides", "Extreme Fare-per-km Rides"], z=1010),
                _visual_chart("p06_ch_speed", "clusteredBarChart", 734, 204, 534, 228, "Speed Anomaly Distribution by Service", ("dim_service", "display_name"), ["Speed > 60 km/h Rides", "Extreme Speed (>100 km/h) Rides", "Low Speed (<3 km/h) Rides"], z=1011, show_labels=False),
                _visual_card("p06_card_canctel", 194, 442, 172, 82, "Cancelled w/ Telemetry", "Cancelled Rides with Telemetry", 1012, "16D"),
                _visual_card("p06_card_rawloop", 374, 442, 172, 82, "Raw Self-Loop Trips", "Raw Self-Loop Rides", 1013, "16D"),
                _visual_card("p06_card_intra", 554, 442, 170, 82, "Intra-Area Trips", "Intra-Area (Base Locality) Rides", 1014, "16D"),
                _visual_table("p06_tbl_integrity", 194, 532, 530, 138, "Data Integrity Summary", [("dim_ride_status", "display_status")], ["Total Rides", "Duplicate Ride IDs", "Implausible Speed Rides", "Implausible Speed Rate"], z=1015),
                _visual_textbox("p06_box_limits", 734, 442, 534, 228, f"SYNTHETIC DATASET LIMITATIONS\n• {disclaimer}\n• Zero driver or customer identifiers (ratings & LTV unsupported).\n• Zero GPS coordinates (no geographic maps or heatmaps).\n• Gross customer fare only (Cash & Card rails absent; fare-distance r = -0.0047).\n• All 50,000 rows retained non-destructively across 12 quality flags (2,296 exact < 3 km/h).", color="#202124", bg_color="#FFFBEB", font_size="9.5pt", z=1016),
                _visual_banner("p06_banner", disclaimer),
            ],
        },
        # PAGE 7 — Locality Detail (Hidden Drillthrough Target with valid filterConfig)
        {
            "id": "p07_locality_drillthrough",
            "displayName": "Locality Detail (Drillthrough)",
            "width": 1280,
            "height": 720,
            "hidden": True,
            "filterConfig": {
                "filters": [
                    {
                        "name": "flt_base_locality",
                        "field": _col_ref("dim_location", "derived_base_locality"),
                        "type": "Categorical",
                    }
                ]
            },
            "pageBinding": {
                "name": "drillthrough_locality",
                "type": "Drillthrough",
                "parameters": [
                    {
                        "name": "param_base_locality",
                        "boundFilter": "flt_base_locality",
                        "fieldExpr": _col_ref("dim_location", "derived_base_locality"),
                    }
                ],
            },
            "visuals": [
                _visual_card("p07_kpi_pick", 20, 24, 300, 88, "Locality Pickup Rides", "Pickup Rides", 1001, "18D"),
                _visual_card("p07_kpi_drop", 332, 24, 300, 88, "Locality Drop Rides", "Drop Rides", 1002, "18D"),
                _visual_card("p07_kpi_gmv", 644, 24, 300, 88, "Locality Pickup Gross Value (Assumed INR)", "Gross Completed Booking Value", 1003, "15D"),
                _visual_card("p07_kpi_canc", 956, 24, 304, 88, "Locality Cancellation Rate", "Cancellation Rate", 1004, "18D"),
                _visual_table("p07_tbl_suffix", 20, 130, 1240, 530, "Raw Synthetic Locality Strings & Suffix Breakdown for Selected Base Locality", [("dim_location", "original_locality_name"), ("dim_location", "extracted_suffix"), ("dim_location", "is_synthetic_non_bangalore_suffix")], ["Pickup Rides", "Drop Rides", "Gross Completed Booking Value", "Avg Completed Distance (km)"], 1005),
            ],
        },
        # PAGE 8 — KPI Definition Report-Page Tooltip (Hidden)
        {
            "id": "p08_kpi_tooltip",
            "displayName": "KPI Definitions Tooltip",
            "width": 360,
            "height": 220,
            "hidden": True,
            "pageBinding": {"name": "tooltip_kpi", "type": "Tooltip"},
            "visuals": [
                _visual_card("p08_tt_rides", 12, 12, 164, 72, "Total Rides", "Total Rides", 1001, "14D"),
                _visual_card("p08_tt_gmv", 184, 12, 164, 72, "Gross Booking Value", "Gross Completed Booking Value", 1002, "11D"),
                _visual_card("p08_tt_comp", 12, 92, 164, 72, "Completion Rate", "Completion Rate", 1003, "14D"),
                _visual_card("p08_tt_imp", 184, 92, 164, 72, "Implausible Speed %", "Implausible Speed Rate", 1004, "14D"),
                _visual_textbox("p08_tt_note", 12, 172, 336, 38, "Gross Completed Booking Value (Assumed INR) — Simulated dataset, not actual Rapido data.", color="#202124", bg_color="#FFFBEB", font_size="8pt", z=2500),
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
        }
        if page.get("hidden"):
            page_json["visibility"] = "HiddenInViewMode"
        if "filterConfig" in page:
            page_json["filterConfig"] = page["filterConfig"]
        if "pageBinding" in page:
            page_json["pageBinding"] = page["pageBinding"]
        _write_json(pdir / "page.json", page_json)

        for vis in page["visuals"]:
            _write_json(pdir / "visuals" / vis["name"] / "visual.json", vis)
            total_visuals += 1

    return {
        "report_dir": str(report_dir).replace("\\", "/"),
        "page_count": len(pages_spec),
        "visible_pages": [p["displayName"] for p in pages_spec if not p.get("hidden")],
        "support_pages": [p["displayName"] for p in pages_spec if p.get("hidden")],
        "total_visuals": total_visuals,
    }
