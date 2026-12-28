"""Executive 9-sheet Excel workbook generator with Excel Tables, live formulas, CF, and native charts."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule, DataBarRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.worksheet.worksheet import Worksheet

from rapidopulse.eda.config import EXCEL_WORKBOOK_PATH, GOVERNANCE_DISCLAIMER, OBSERVED_PAYMENT_METHODS

# Palette (clean corporate navy/slate theme)
NAVY_FILL = PatternFill("solid", fgColor="1B365D")
SLATE_FILL = PatternFill("solid", fgColor="2C4D75")
SUBHEADER_FILL = PatternFill("solid", fgColor="D9E2EC")
TOTAL_FILL = PatternFill("solid", fgColor="EDF2F7")
WARN_FILL = PatternFill("solid", fgColor="FFF4E5")
PASS_FILL = PatternFill("solid", fgColor="E6F4EA")
FAIL_FILL = PatternFill("solid", fgColor="FCE8E6")
CRIT_FILL = PatternFill("solid", fgColor="F8D7DA")
HIGH_FILL = PatternFill("solid", fgColor="FFE5B4")
MED_FILL = PatternFill("solid", fgColor="FFF9C4")

TITLE_FONT = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
SUBTITLE_FONT = Font(name="Calibri", size=10, italic=True, color="7C2D12")
SECTION_FONT = Font(name="Calibri", size=11, bold=True, color="1B365D")
HEADER_FONT = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
BOLD_FONT = Font(name="Calibri", size=10, bold=True, color="111827")
BODY_FONT = Font(name="Calibri", size=10, color="1F2937")
PASS_FONT = Font(name="Calibri", size=10, bold=True, color="137333")
FAIL_FONT = Font(name="Calibri", size=10, bold=True, color="B91C1C")

THIN_BORDER = Border(
    left=Side(style="thin", color="D1D5DB"),
    right=Side(style="thin", color="D1D5DB"),
    top=Side(style="thin", color="D1D5DB"),
    bottom=Side(style="thin", color="D1D5DB"),
)
TOTAL_BORDER = Border(
    top=Side(style="thin", color="1B365D"),
    bottom=Side(style="double", color="1B365D"),
    left=Side(style="thin", color="D1D5DB"),
    right=Side(style="thin", color="D1D5DB"),
)

FMT_INT = "#,##0"
FMT_INR = '"INR "#,##0.00'
FMT_DEC2 = "#,##0.00"
FMT_DEC4 = "0.0000"
FMT_PCT = "0.00%"


def _style_banner(ws: Worksheet, title: str, note: str, max_col: int) -> None:
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max_col)
    c1 = ws.cell(row=1, column=1, value=title)
    c1.font = TITLE_FONT
    c1.fill = NAVY_FILL
    c1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 28

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max_col)
    c2 = ws.cell(row=2, column=1, value=note)
    c2.font = SUBTITLE_FONT
    c2.fill = WARN_FILL
    c2.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
    ws.row_dimensions[2].height = 26


def _add_section_header(ws: Worksheet, row: int, text: str, max_col: int = 8) -> None:
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=max_col)
    cell = ws.cell(row=row, column=1, value=text)
    cell.font = SECTION_FONT
    cell.fill = SUBHEADER_FILL
    cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[row].height = 21


def _add_excel_table(
    ws: Worksheet,
    table_name: str,
    start_row: int,
    start_col: int,
    headers: list[str],
    rows: list[list[Any]],
    col_formats: dict[int, str] | None = None,
    total_row: list[Any] | None = None,
) -> int:
    """Write a formatted Excel Table (with autofilters) and optional dynamic Total row below it."""
    n_cols = len(headers)
    for j, h in enumerate(headers):
        cell = ws.cell(row=start_row, column=start_col + j, value=h)
        cell.font = HEADER_FONT
        cell.fill = SLATE_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws.row_dimensions[start_row].height = 24

    for i, rdata in enumerate(rows, start=1):
        r_idx = start_row + i
        for j, val in enumerate(rdata):
            cell = ws.cell(row=r_idx, column=start_col + j, value=val)
            cell.font = BODY_FONT
            cell.border = THIN_BORDER
            if col_formats and j in col_formats:
                cell.number_format = col_formats[j]
            if isinstance(val, (int, float)) or (isinstance(val, str) and val.startswith("=")):
                cell.alignment = Alignment(horizontal="right", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

    end_row = start_row + len(rows)
    ref = f"{get_column_letter(start_col)}{start_row}:{get_column_letter(start_col + n_cols - 1)}{end_row}"
    tbl = Table(displayName=table_name, ref=ref)
    tbl.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )
    ws.add_table(tbl)

    last_row = end_row
    if total_row is not None:
        t_idx = end_row + 1
        for j, val in enumerate(total_row):
            cell = ws.cell(row=t_idx, column=start_col + j, value=val)
            cell.font = BOLD_FONT
            cell.fill = TOTAL_FILL
            cell.border = TOTAL_BORDER
            if col_formats and j in col_formats:
                cell.number_format = col_formats[j]
            if isinstance(val, (int, float)) or (isinstance(val, str) and val.startswith("=")):
                cell.alignment = Alignment(horizontal="right", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")
        last_row = t_idx

    return last_row


def _autofit_columns(ws: Worksheet, min_width: int = 12, max_width: int = 44) -> None:
    for col_cells in ws.columns:
        col_idx = col_cells[0].column
        col_letter = get_column_letter(col_idx)
        max_len = min_width
        for cell in col_cells:
            if cell.row in (1, 2):
                continue
            val = cell.value
            if val is None:
                continue
            text = str(val)
            if text.startswith("="):
                max_len = max(max_len, 16)
            else:
                first_line = max(text.splitlines(), key=len) if text else ""
                max_len = max(max_len, len(first_line) + 3)
        ws.column_dimensions[col_letter].width = min(max_len, max_width)


def _setup_sheet_views(ws: Worksheet, freeze_cell: str = "A5") -> None:
    ws.views.sheetView[0].showGridLines = True
    ws.freeze_panes = freeze_cell
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0


def build_phase1_excel_workbook(
    metrics: dict[str, Any],
    stats_results: dict[str, Any],
    output_path: Path = EXCEL_WORKBOOK_PATH,
) -> Path:
    """Create the 9-sheet RapidoPulse_Business_Analytics.xlsx workbook."""
    wb = Workbook()

    # Create all 9 sheets in exact required order
    ws_exec = wb.active
    ws_exec.title = "Executive Summary"
    ws_book = wb.create_sheet("Booking Overview")
    ws_svc = wb.create_sheet("Service Performance")
    ws_fare = wb.create_sheet("Fare Analysis")
    ws_temp = wb.create_sheet("Temporal Analysis")
    ws_loc = wb.create_sheet("Location Analysis")
    ws_ops = wb.create_sheet("Operational Analysis")
    ws_pay = wb.create_sheet("Payment Analysis")
    ws_dq = wb.create_sheet("Data Quality")

    # =========================================================================
    # SHEET 2: Booking Overview
    # =========================================================================
    exec_m = metrics["executive_overview"]
    _style_banner(ws_book, "RapidoPulse — Booking Overview", GOVERNANCE_DISCLAIMER, max_col=7)
    _add_section_header(ws_book, 4, "1. Booking Status Breakdown (All 50,000 Records Retained)", max_col=7)

    book_rows = [
        [
            "Completed",
            exec_m["completed_bookings"],
            "=B6/$B$8",
            exec_m["completed_gross_fare_value_inr"],
            "=IF(B6>0,D6/B6,0)",
            "Populated fare & digital payment method",
        ],
        [
            "Cancelled",
            exec_m["cancelled_bookings"],
            "=B7/$B$8",
            exec_m["cancelled_booking_fare_inr"],
            "=IF(B7>0,D7/B7,0)",
            "Null fare & literal 'nan' payment; retains quoted distance/duration",
        ],
    ]
    _add_excel_table(
        ws_book,
        "tbl_booking_status",
        start_row=5,
        start_col=1,
        headers=[
            "Ride Status",
            "Booking Count",
            "Share of Total",
            "Recorded Gross Fare (Assumed INR)",
            "Avg Fare per Booking",
            "Governance Note",
        ],
        rows=book_rows,
        col_formats={1: FMT_INT, 2: FMT_PCT, 3: FMT_INR, 4: FMT_INR},
        total_row=["Total All Bookings", "=SUM(B6:B7)", "=SUM(C6:C7)", "=SUM(D6:D7)", "=D8/B6", "Avg denominator = Completed bookings"],
    )

    _add_section_header(ws_book, 11, "2. Passenger Mobility vs Parcel Logistics Split", max_col=7)
    sl_rows = []
    for idx, r in enumerate(metrics["service_performance"]["by_service_line"], start=13):
        sl_rows.append(
            [
                r["service_line"],
                r["completed_bookings"],
                r["cancelled_bookings"],
                f"=B{idx}+C{idx}",
                f"=D{idx}/$D$15",
                f"=B{idx}/D{idx}",
                r["completed_gross_fare_inr"],
            ]
        )
    _add_excel_table(
        ws_book,
        "tbl_service_line",
        start_row=12,
        start_col=1,
        headers=[
            "Service Line",
            "Completed Bookings",
            "Cancelled Bookings",
            "Total Bookings",
            "Volume Share",
            "Completion Rate",
            "Completed Gross Fare (INR)",
        ],
        rows=sl_rows,
        col_formats={1: FMT_INT, 2: FMT_INT, 3: FMT_INT, 4: FMT_PCT, 5: FMT_PCT, 6: FMT_INR},
        total_row=["Total", "=SUM(B13:B14)", "=SUM(C13:C14)", "=SUM(D13:D14)", "=SUM(E13:E14)", "=B15/D15", "=SUM(G13:G14)"],
    )

    chart_book = BarChart()
    chart_book.type = "col"
    chart_book.grouping = "stacked"
    chart_book.overlap = 100
    chart_book.title = "Completed vs Cancelled Bookings by Service Line"
    chart_book.y_axis.title = "Bookings"
    data_ref = Reference(ws_book, min_col=2, max_col=3, min_row=12, max_row=14)
    cats_ref = Reference(ws_book, min_col=1, min_row=13, max_row=14)
    chart_book.add_data(data_ref, titles_from_data=True)
    chart_book.set_categories(cats_ref)
    chart_book.width = 16
    chart_book.height = 9
    ws_book.add_chart(chart_book, "A18")
    _autofit_columns(ws_book)
    _setup_sheet_views(ws_book)

    # =========================================================================
    # SHEET 3: Service Performance
    # =========================================================================
    _style_banner(ws_svc, "RapidoPulse — Service Category Performance", GOVERNANCE_DISCLAIMER, max_col=13)
    _add_section_header(ws_svc, 4, "Service Category Metrics (Passenger Mobility & Parcel Logistics)", max_col=13)

    svc_rows = []
    for idx, r in enumerate(metrics["service_performance"]["by_service"], start=6):
        svc_rows.append(
            [
                r["service"],
                r["service_line"],
                r["completed_bookings"],
                r["cancelled_bookings"],
                f"=C{idx}+D{idx}",
                f"=E{idx}/$E$11",
                f"=D{idx}/E{idx}",
                r["base_ride_charge_inr"],
                r["misc_charge_inr"],
                f"=H{idx}+I{idx}",
                f"=J{idx}/$J$11",
                f"=J{idx}/C{idx}",
                r["avg_completed_distance_km"],
                r["avg_completed_duration_min"],
            ]
        )
    _add_excel_table(
        ws_svc,
        "tbl_service_perf",
        start_row=5,
        start_col=1,
        headers=[
            "Service",
            "Service Line",
            "Completed",
            "Cancelled",
            "Total Bookings",
            "Volume Share",
            "Cancellation Rate",
            "Base Ride Charge (INR)",
            "Misc Charge (INR)",
            "Completed Gross Fare (INR)",
            "Gross Fare Share",
            "Avg Completed Fare (INR)",
            "Avg Comp. Dist (km)",
            "Avg Comp. Dur (min)",
        ],
        rows=svc_rows,
        col_formats={
            2: FMT_INT,
            3: FMT_INT,
            4: FMT_INT,
            5: FMT_PCT,
            6: FMT_PCT,
            7: FMT_INR,
            8: FMT_INR,
            9: FMT_INR,
            10: FMT_PCT,
            11: FMT_INR,
            12: FMT_DEC2,
            13: FMT_DEC2,
        },
        total_row=[
            "Total / Overall",
            "All Services",
            "=SUM(C6:C10)",
            "=SUM(D6:D10)",
            "=SUM(E6:E10)",
            "=SUM(F6:F10)",
            "=D11/E11",
            "=SUM(H6:H10)",
            "=SUM(I6:I10)",
            "=SUM(J6:J10)",
            "=SUM(K6:K10)",
            "=J11/C11",
            exec_m["completed_avg_distance_km"],
            exec_m["completed_avg_duration_min"],
        ],
    )
    ws_svc.conditional_formatting.add(
        "J6:J10", DataBarRule(start_type="num", start_value=0, end_type="max", color="2E86C1")
    )
    ws_svc.conditional_formatting.add(
        "G6:G10",
        ColorScaleRule(
            start_type="min", start_color="E6F4EA", mid_type="percentile", mid_value=50, mid_color="FFF9C4", end_type="max", end_color="F8D7DA"
        ),
    )

    c_svc1 = BarChart()
    c_svc1.type = "col"
    c_svc1.title = "Total Bookings by Service Category"
    c_svc1.y_axis.title = "Bookings"
    c_svc1.legend = None
    c_svc1.add_data(Reference(ws_svc, min_col=5, min_row=5, max_row=10), titles_from_data=True)
    c_svc1.set_categories(Reference(ws_svc, min_col=1, min_row=6, max_row=10))
    c_svc1.width = 14
    c_svc1.height = 9
    ws_svc.add_chart(c_svc1, "A14")

    c_svc2 = BarChart()
    c_svc2.type = "col"
    c_svc2.title = "Completed Gross Booking Value by Service (Assumed INR)"
    c_svc2.y_axis.title = "INR"
    c_svc2.legend = None
    c_svc2.add_data(Reference(ws_svc, min_col=10, min_row=5, max_row=10), titles_from_data=True)
    c_svc2.set_categories(Reference(ws_svc, min_col=1, min_row=6, max_row=10))
    c_svc2.width = 14
    c_svc2.height = 9
    ws_svc.add_chart(c_svc2, "H14")
    _autofit_columns(ws_svc)
    _setup_sheet_views(ws_svc)

    # =========================================================================
    # SHEET 4: Fare Analysis
    # =========================================================================
    fare_m = metrics["fare_analysis"]
    _style_banner(ws_fare, "RapidoPulse — Gross Fare Analysis & Financial Reconciliation", GOVERNANCE_DISCLAIMER, max_col=8)
    _add_section_header(ws_fare, 4, "1. Fare Components & 3-Way Reconciliation (Assumed INR — NOT Rapido Net Revenue)", max_col=6)

    fs = fare_m["summary"]
    fare_comp_rows = [
        ["Base Ride Charge (Completed)", fs["base_ride_charge_inr"], "=B6/$B$8", "ride_status = 'completed'"],
        ["Miscellaneous Charge (Completed)", fs["misc_charge_inr"], "=B7/$B$8", "ride_status = 'completed' (8 rides = 0.00)"],
        ["Completed Gross Fare Value", "=B6+B7", "=B8/$B$8", "Reconciled sum of Base + Misc"],
        ["Cancelled Booking Recorded Fare", fs["cancelled_booking_fare_inr"], "=B9/$B$8", "ride_status = 'cancelled' (100% NULL)"],
        ["Total Recorded Fare (All 50,000 Rows)", fs["total_recorded_fare_all_inr"], "=B10/$B$8", "Matches Completed Gross Fare exactly"],
        ["Reconciliation: Base + Misc vs Total", "=IF(ABS(B8-B10)<0.01,\"PASS\",\"FAIL\")", "", "Exact paise diff = 0"],
    ]
    _add_excel_table(
        ws_fare,
        "tbl_fare_components",
        start_row=5,
        start_col=1,
        headers=["Financial Component", "Amount (Assumed INR)", "Share of Gross Fare", "Filter / Definition"],
        rows=fare_comp_rows,
        col_formats={1: FMT_INR, 2: FMT_PCT},
    )
    ws_fare.conditional_formatting.add(
        "B11:B11", CellIsRule(operator="equal", formula=['"PASS"'], fill=PASS_FILL, font=PASS_FONT)
    )

    _add_section_header(ws_fare, 14, "2. Completed Fare Band Distribution", max_col=6)
    fb_rows = []
    for idx, r in enumerate(fare_m["fare_bands"], start=16):
        fb_rows.append(
            [
                r["fare_band_inr"],
                r["completed_bookings"],
                f"=B{idx}/$B$21",
                r["gross_fare_inr"],
                f"=D{idx}/$D$21",
                f"=D{idx}/B{idx}",
            ]
        )
    _add_excel_table(
        ws_fare,
        "tbl_fare_bands",
        start_row=15,
        start_col=1,
        headers=["Fare Band (INR)", "Completed Bookings", "Booking Share", "Gross Fare (INR)", "Gross Fare Share", "Avg Fare (INR)"],
        rows=fb_rows,
        col_formats={1: FMT_INT, 2: FMT_PCT, 3: FMT_INR, 4: FMT_PCT, 5: FMT_INR},
        total_row=["Total Completed", "=SUM(B16:B20)", "=SUM(C16:C20)", "=SUM(D16:D20)", "=SUM(E16:E20)", "=D21/B21"],
    )

    _add_section_header(ws_fare, 24, "3. Implied Fare-per-km Outlier Distribution (Ratio Tails)", max_col=4)
    fpk_rows = []
    for idx, r in enumerate(fare_m["fare_per_km_bands"], start=26):
        fpk_rows.append(
            [
                r["fare_per_km_band"],
                r["completed_bookings"],
                f"=B{idx}/$B$32",
                "Extreme Tail" if r["fare_per_km_band"] in ("<= 5 /km", "> 100 /km") else "Core / Elevated",
            ]
        )
    _add_excel_table(
        ws_fare,
        "tbl_fpk_bands",
        start_row=25,
        start_col=1,
        headers=["Fare-per-km Band", "Completed Bookings", "Share of Completed", "Outlier Status"],
        rows=fpk_rows,
        col_formats={1: FMT_INT, 2: FMT_PCT},
        total_row=["Total Completed", "=SUM(B26:B31)", "=SUM(C26:C31)", "4,164 >100/km | 3,050 <5/km"],
    )
    ws_fare.conditional_formatting.add(
        "D26:D31", CellIsRule(operator="equal", formula=['"Extreme Tail"'], fill=CRIT_FILL, font=FAIL_FONT)
    )

    c_fare = BarChart()
    c_fare.type = "col"
    c_fare.title = "Completed Bookings by Gross Fare Band (INR)"
    c_fare.y_axis.title = "Completed Bookings"
    c_fare.legend = None
    c_fare.add_data(Reference(ws_fare, min_col=2, min_row=15, max_row=20), titles_from_data=True)
    c_fare.set_categories(Reference(ws_fare, min_col=1, min_row=16, max_row=20))
    c_fare.width = 14
    c_fare.height = 9
    ws_fare.add_chart(c_fare, "H5")
    _autofit_columns(ws_fare)
    _setup_sheet_views(ws_fare)

    # =========================================================================
    # SHEET 5: Temporal Analysis
    # =========================================================================
    temp_m = metrics["temporal_analysis"]
    _style_banner(ws_temp, "RapidoPulse — Temporal Analysis (Complete vs Partial Months & Normalized DOW)", GOVERNANCE_DISCLAIMER, max_col=12)
    _add_section_header(ws_temp, 4, "1. Monthly Summary (Complete Month vs Partial Boundary Months)", max_col=10)

    mo_rows = []
    for idx, r in enumerate(temp_m["monthly"], start=6):
        mo_rows.append(
            [
                r["year_month"],
                r["month_status"],
                r["first_date"],
                r["last_date"],
                r["observed_days"],
                r["calendar_days"],
                f"=E{idx}/F{idx}",
                r["total_bookings"],
                f"=H{idx}/E{idx}",
                r["completed_gross_fare_inr"],
            ]
        )
    _add_excel_table(
        ws_temp,
        "tbl_monthly",
        start_row=5,
        start_col=1,
        headers=[
            "Year-Month",
            "Month Status",
            "First Date",
            "Last Date",
            "Observed Days",
            "Calendar Days",
            "Coverage %",
            "Total Bookings",
            "Avg Bookings / Active Day",
            "Completed Gross Fare (INR)",
        ],
        rows=mo_rows,
        col_formats={4: FMT_INT, 5: FMT_INT, 6: FMT_PCT, 7: FMT_INT, 8: FMT_DEC2, 9: FMT_INR},
        total_row=["Total Window", "1 Complete + 2 Partial", "2024-06-17", "2024-08-16", "=SUM(E6:E8)", "=SUM(F6:F8)", "=E9/F9", "=SUM(H6:H8)", "=H9/E9", "=SUM(J6:J8)"],
    )
    ws_temp.conditional_formatting.add(
        "B6:B8", CellIsRule(operator="equal", formula=['"Partial Month"'], fill=HIGH_FILL, font=BOLD_FONT)
    )
    ws_temp.conditional_formatting.add(
        "B6:B8", CellIsRule(operator="equal", formula=['"Complete Month"'], fill=PASS_FILL, font=PASS_FONT)
    )

    _add_section_header(ws_temp, 12, "2. Day-of-Week Distribution (Normalized per Calendar Occurrence)", max_col=8)
    dow_rows = []
    for idx, r in enumerate(temp_m["day_of_week"], start=14):
        dow_rows.append(
            [
                r["day_of_week"],
                r["day_type"],
                r["calendar_occurrences"],
                r["total_bookings"],
                f"=D{idx}/$D$21",
                f"=D{idx}/C{idx}",
                r["cancellation_rate_pct"] / 100.0,
                r["completed_gross_fare_inr"],
            ]
        )
    _add_excel_table(
        ws_temp,
        "tbl_dow",
        start_row=13,
        start_col=1,
        headers=[
            "Day of Week",
            "Day Type",
            "Occurrences",
            "Total Bookings",
            "Raw Share",
            "Normalized Avg / Occurrence",
            "Cancellation Rate",
            "Completed Gross Fare (INR)",
        ],
        rows=dow_rows,
        col_formats={2: FMT_INT, 3: FMT_INT, 4: FMT_PCT, 5: FMT_DEC2, 6: FMT_PCT, 7: FMT_INR},
        total_row=["All Days", "45 WD / 16 WE", "=SUM(C14:C20)", "=SUM(D14:D20)", "=SUM(E14:E20)", "=D21/C21", "='Booking Overview'!B7/'Booking Overview'!B8", "=SUM(H14:H20)"],
    )

    _add_section_header(ws_temp, 24, "3. Hourly Booking Distribution & Service Mix (00:00 - 23:00)", max_col=11)
    hr_rows = []
    for idx, r in enumerate(temp_m["hourly"], start=26):
        hr_rows.append(
            [
                r["hour_label"],
                r["day_part"],
                r["total_bookings"],
                f"=C{idx}/$C$50",
                r["completed_bookings"],
                r["cancelled_bookings"],
                r["svc_bike"],
                r["svc_auto"],
                r["svc_cab_economy"],
                r["svc_parcel"],
                r["svc_bike_lite"],
            ]
        )
    _add_excel_table(
        ws_temp,
        "tbl_hourly",
        start_row=25,
        start_col=1,
        headers=[
            "Hour",
            "Day Part",
            "Total Bookings",
            "Hourly Share",
            "Completed",
            "Cancelled",
            "bike",
            "auto",
            "cab economy",
            "parcel",
            "bike lite",
        ],
        rows=hr_rows,
        col_formats={2: FMT_INT, 3: FMT_PCT, 4: FMT_INT, 5: FMT_INT, 6: FMT_INT, 7: FMT_INT, 8: FMT_INT, 9: FMT_INT, 10: FMT_INT},
        total_row=["Total", "24 Hours", "=SUM(C26:C49)", "=SUM(D26:D49)", "=SUM(E26:E49)", "=SUM(F26:F49)", "=SUM(G26:G49)", "=SUM(H26:H49)", "=SUM(I26:I49)", "=SUM(J26:J49)", "=SUM(K26:K49)"],
    )

    _add_section_header(ws_temp, 53, "4. Daily Booking Series (All 61 Calendar Days)", max_col=7)
    dy_rows = [
        [
            r["date"],
            r["day_of_week"],
            r["month_status"],
            r["total_bookings"],
            r["completed_bookings"],
            r["cancelled_bookings"],
            r["completed_gross_fare_inr"],
        ]
        for r in temp_m["daily"]
    ]
    _add_excel_table(
        ws_temp,
        "tbl_daily",
        start_row=54,
        start_col=1,
        headers=["Date", "Day of Week", "Month Status", "Total Bookings", "Completed", "Cancelled", "Completed Gross Fare (INR)"],
        rows=dy_rows,
        col_formats={3: FMT_INT, 4: FMT_INT, 5: FMT_INT, 6: FMT_INR},
        total_row=["Total (61 Days)", "", "", "=SUM(D55:D115)", "=SUM(E55:E115)", "=SUM(F55:F115)", "=SUM(G55:G115)"],
    )

    c_hr = BarChart()
    c_hr.type = "col"
    c_hr.title = "Hourly Booking Distribution (Uniform: chi2=23.10, p=0.455)"
    c_hr.y_axis.title = "Bookings"
    c_hr.legend = None
    c_hr.add_data(Reference(ws_temp, min_col=3, min_row=25, max_row=49), titles_from_data=True)
    c_hr.set_categories(Reference(ws_temp, min_col=1, min_row=26, max_row=49))
    c_hr.width = 16
    c_hr.height = 9
    ws_temp.add_chart(c_hr, "M5")

    c_dy = LineChart()
    c_dy.title = "Daily Booking Volume (2024-06-17 to 2024-08-16)"
    c_dy.y_axis.title = "Bookings / Day"
    c_dy.legend = None
    c_dy.add_data(Reference(ws_temp, min_col=4, min_row=54, max_row=115), titles_from_data=True)
    c_dy.set_categories(Reference(ws_temp, min_col=1, min_row=55, max_row=115))
    c_dy.width = 16
    c_dy.height = 9
    ws_temp.add_chart(c_dy, "M22")
    _autofit_columns(ws_temp)
    _setup_sheet_views(ws_temp)

    # =========================================================================
    # SHEET 6: Location Analysis
    # =========================================================================
    loc_m = metrics["location_analysis"]
    _style_banner(
        ws_loc,
        "RapidoPulse — Derived Base Locality Analysis (No GPS Coordinates)",
        loc_m["governance_note"],
        max_col=10,
    )
    _add_section_header(ws_loc, 4, "1. Top 25 Derived Base Bangalore Localities (by Combined Touchpoints)", max_col=7)

    loc_rows = []
    for idx, r in enumerate(loc_m["top_combined_base_localities"], start=6):
        loc_rows.append(
            [
                r["derived_base_locality"],
                r["pickup_bookings"],
                r["drop_bookings"],
                f"=B{idx}+C{idx}",
                f"=B{idx}-C{idx}",
                r["completed_gross_fare_inr"],
                r["cancellation_rate_pct"] / 100.0,
            ]
        )
    _add_excel_table(
        ws_loc,
        "tbl_top_localities",
        start_row=5,
        start_col=1,
        headers=[
            "Derived Base Locality",
            "Pickup Bookings",
            "Drop Bookings",
            "Total Touchpoints",
            "Net (Pickup - Drop)",
            "Pickup Completed Gross Fare (INR)",
            "Pickup Canc. Rate",
        ],
        rows=loc_rows,
        col_formats={1: FMT_INT, 2: FMT_INT, 3: FMT_INT, 4: FMT_INT, 5: FMT_INR, 6: FMT_PCT},
        total_row=["Top 25 Subtotal", "=SUM(B6:B30)", "=SUM(C6:C30)", "=SUM(D6:D30)", "=SUM(E6:E30)", "=SUM(F6:F30)", "=AVERAGE(G6:G30)"],
    )
    ws_loc.conditional_formatting.add(
        "D6:D30", DataBarRule(start_type="num", start_value=0, end_type="max", color="1F618D")
    )

    _add_section_header(ws_loc, 34, "2. Top 20 Derived Base OD Corridors (Showing Synthetic Distance Dispersion)", max_col=7)
    od_rows = [
        [
            r["base_od_corridor"],
            r["bookings"],
            r["completed_bookings"],
            r["avg_distance_km"],
            r["min_distance_km"],
            r["max_distance_km"],
            r["distance_range_km"],
        ]
        for r in loc_m["top_base_od_corridors"][:20]
    ]
    _add_excel_table(
        ws_loc,
        "tbl_top_corridors",
        start_row=35,
        start_col=1,
        headers=[
            "Derived Base OD Corridor",
            "Total Bookings",
            "Completed",
            "Avg Dist (km)",
            "Min Dist (km)",
            "Max Dist (km)",
            "Dist Range (km)",
        ],
        rows=od_rows,
        col_formats={1: FMT_INT, 2: FMT_INT, 3: FMT_DEC2, 4: FMT_DEC2, 5: FMT_DEC2, 6: FMT_DEC2},
    )

    _add_section_header(ws_loc, 58, "3. Service Mix Across Top 15 Derived Pickup Localities", max_col=7)
    sloc_rows = []
    for idx, r in enumerate(loc_m["service_by_top15_pickup_locality"], start=60):
        sloc_rows.append(
            [
                r["derived_base_locality"],
                r["bike"],
                r["auto"],
                r["cab economy"],
                r["parcel"],
                r["bike lite"],
                f"=SUM(B{idx}:F{idx})",
            ]
        )
    _add_excel_table(
        ws_loc,
        "tbl_loc_service",
        start_row=59,
        start_col=1,
        headers=["Derived Base Pickup Locality", "bike", "auto", "cab economy", "parcel", "bike lite", "Total Pickups"],
        rows=sloc_rows,
        col_formats={1: FMT_INT, 2: FMT_INT, 3: FMT_INT, 4: FMT_INT, 5: FMT_INT, 6: FMT_INT},
    )

    c_loc = BarChart()
    c_loc.type = "bar"
    c_loc.title = "Top 15 Derived Base Localities (Pickup Bookings)"
    c_loc.x_axis.title = "Bookings"
    c_loc.legend = None
    c_loc.add_data(Reference(ws_loc, min_col=2, min_row=5, max_row=20), titles_from_data=True)
    c_loc.set_categories(Reference(ws_loc, min_col=1, min_row=6, max_row=20))
    c_loc.width = 15
    c_loc.height = 11
    ws_loc.add_chart(c_loc, "I5")
    _autofit_columns(ws_loc)
    _setup_sheet_views(ws_loc)

    # =========================================================================
    # SHEET 7: Operational Analysis
    # =========================================================================
    ops_m = metrics["operational_analysis"]
    _style_banner(ws_ops, "RapidoPulse — Operational Telemetry & Speed Anomaly Monitoring", GOVERNANCE_DISCLAIMER, max_col=10)
    _add_section_header(ws_ops, 4, "1. Implied Average Speed Distribution (distance / (duration / 60))", max_col=6)

    spd_rows = []
    for idx, r in enumerate(ops_m["speed_bands"], start=6):
        spd_rows.append(
            [
                r["speed_band"],
                r["all_bookings"],
                f"=B{idx}/$B$13",
                r["completed_bookings"],
                f"=D{idx}/$D$13",
                "Anomaly Flag" if r["is_anomaly_band"] else "Urban Plausible",
            ]
        )
    _add_excel_table(
        ws_ops,
        "tbl_speed_bands",
        start_row=5,
        start_col=1,
        headers=["Implied Speed Band", "All Bookings", "All Share", "Completed Bookings", "Completed Share", "Plausibility Status"],
        rows=spd_rows,
        col_formats={1: FMT_INT, 2: FMT_PCT, 3: FMT_INT, 4: FMT_PCT},
        total_row=["Total", "=SUM(B6:B12)", "=SUM(C6:C12)", "=SUM(D6:D12)", "=SUM(E6:E12)", "19.71% flagged (<3 or >60 km/h)"],
    )
    ws_ops.conditional_formatting.add(
        "F6:F12", CellIsRule(operator="equal", formula=['"Anomaly Flag"'], fill=CRIT_FILL, font=FAIL_FONT)
    )

    _add_section_header(ws_ops, 16, "2. Completed Speed & Anomaly Breakdown by Service", max_col=9)
    ss_rows = [
        [
            r["service"],
            r["completed_bookings"],
            r["completed_median_speed_kmh"],
            r["completed_mean_speed_kmh"],
            r["completed_max_speed_kmh"],
            r["completed_gt_60_count"],
            r["completed_gt_60_pct"] / 100.0,
            r["completed_gt_100_count"],
            r["completed_lt_3_count"],
        ]
        for r in ops_m["speed_by_service"]
    ]
    _add_excel_table(
        ws_ops,
        "tbl_speed_service",
        start_row=17,
        start_col=1,
        headers=[
            "Service",
            "Completed",
            "Median Speed (km/h)",
            "Mean Speed (km/h)",
            "Max Speed (km/h)",
            "> 60 km/h Count",
            "> 60 km/h Rate",
            "> 100 km/h Count",
            "< 3 km/h Count",
        ],
        rows=ss_rows,
        col_formats={1: FMT_INT, 2: FMT_DEC2, 3: FMT_DEC2, 4: FMT_DEC2, 5: FMT_INT, 6: FMT_PCT, 7: FMT_INT, 8: FMT_INT},
    )

    _add_section_header(ws_ops, 25, "3. Operational Telemetry Anomaly Counters", max_col=5)
    ac = ops_m["anomaly_counts"]
    anom_rows = [
        ["All Bookings Implied Speed > 60 km/h", ac["all_speed_gt_60_kmh"], ac["all_speed_gt_60_pct"] / 100.0, "High"],
        ["Completed Bookings Implied Speed > 60 km/h", ac["completed_speed_gt_60_kmh"], ac["completed_speed_gt_60_pct"] / 100.0, "High"],
        ["All Bookings Total Implausible Speed (<3 or >60 km/h)", ac["all_speed_implausible_total"], ac["all_speed_implausible_pct"] / 100.0, "High"],
        ["Cancelled Bookings Retaining Populated Distance & Duration", ac["cancelled_with_populated_telemetry"], ac["cancelled_with_populated_telemetry_pct"] / 100.0, "High"],
        ["Exact Raw Self-Loop Trips (source == destination)", ac["raw_self_loops"], ac["raw_self_loops"] / 50000.0, "Medium"],
        ["Derived Base-Locality Intra-Area Trips", ac["base_locality_self_loops"], ac["base_locality_self_loops"] / 50000.0, "Low"],
    ]
    _add_excel_table(
        ws_ops,
        "tbl_ops_anomalies",
        start_row=26,
        start_col=1,
        headers=["Operational Anomaly Metric", "Flagged Rows", "Share", "Severity"],
        rows=anom_rows,
        col_formats={1: FMT_INT, 2: FMT_PCT},
    )

    c_ops = BarChart()
    c_ops.type = "col"
    c_ops.title = "Completed Bookings by Implied Speed Band (km/h)"
    c_ops.y_axis.title = "Completed Bookings"
    c_ops.legend = None
    c_ops.add_data(Reference(ws_ops, min_col=4, min_row=5, max_row=12), titles_from_data=True)
    c_ops.set_categories(Reference(ws_ops, min_col=1, min_row=6, max_row=12))
    c_ops.width = 16
    c_ops.height = 9
    ws_ops.add_chart(c_ops, "H4")
    _autofit_columns(ws_ops)
    _setup_sheet_views(ws_ops)

    # =========================================================================
    # SHEET 8: Payment Analysis
    # =========================================================================
    pay_m = metrics["payment_analysis"]
    _style_banner(ws_pay, "RapidoPulse — Payment Channel Analysis (Cash & Cards Absent in Source)", GOVERNANCE_DISCLAIMER, max_col=9)
    _add_section_header(ws_pay, 4, "1. Payment Method Distribution (All 50,000 Bookings Incl. Normalized Cancelled Rows)", max_col=8)

    pay_rows = []
    for idx, r in enumerate(pay_m["overall"], start=6):
        pay_rows.append(
            [
                r["payment_method"],
                r["channel_type"],
                r["total_bookings"],
                f"=C{idx}/$C$11",
                r["completed_bookings"],
                r["completed_gross_fare_inr"],
                f"=F{idx}/$F$11",
                f"=IF(E{idx}>0,F{idx}/E{idx},0)",
            ]
        )
    _add_excel_table(
        ws_pay,
        "tbl_payment_overall",
        start_row=5,
        start_col=1,
        headers=[
            "Payment Method",
            "Channel Group",
            "All Bookings",
            "Share of All",
            "Completed Bookings",
            "Completed Gross Fare (INR)",
            "Share of Gross Fare",
            "Avg Completed Fare (INR)",
        ],
        rows=pay_rows,
        col_formats={2: FMT_INT, 3: FMT_PCT, 4: FMT_INT, 5: FMT_INR, 6: FMT_PCT, 7: FMT_INR},
        total_row=["Total", "All Channels", "=SUM(C6:C10)", "=SUM(D6:D10)", "=SUM(E6:E10)", "=SUM(F6:F10)", "=SUM(G6:G10)", "=F11/E11"],
    )

    _add_section_header(ws_pay, 14, "2. Payment Method by Service Category (Completed Rides Only)", max_col=7)
    ps_rows = []
    for idx, r in enumerate(pay_m["by_service_completed"], start=16):
        ps_rows.append(
            [
                r["service"],
                r["Paytm"],
                r["GPay"],
                r["Amazon Pay"],
                r["QR scan"],
                f"=SUM(B{idx}:E{idx})",
            ]
        )
    _add_excel_table(
        ws_pay,
        "tbl_payment_service",
        start_row=15,
        start_col=1,
        headers=["Service", *OBSERVED_PAYMENT_METHODS, "Completed Total"],
        rows=ps_rows,
        col_formats={1: FMT_INT, 2: FMT_INT, 3: FMT_INT, 4: FMT_INT, 5: FMT_INT},
        total_row=["Total Completed", "=SUM(B16:B20)", "=SUM(C16:C20)", "=SUM(D16:D20)", "=SUM(E16:E20)", "=SUM(F16:F20)"],
    )

    _add_section_header(ws_pay, 24, "3. Absent Real-World Payment Channels (Explicit Disclosure — Not Fabricated)", max_col=4)
    abs_rows = [
        [r["expected_real_world_channel"], r["observed_bookings"], r["status"]]
        for r in pay_m["absent_real_world_channels"]
    ]
    _add_excel_table(
        ws_pay,
        "tbl_absent_payments",
        start_row=25,
        start_col=1,
        headers=["Expected Real-World Channel", "Observed Bookings", "Audit Status"],
        rows=abs_rows,
        col_formats={1: FMT_INT},
    )

    c_pay = BarChart()
    c_pay.type = "col"
    c_pay.title = "Completed Gross Booking Value by Digital Payment Rail (INR)"
    c_pay.y_axis.title = "INR"
    c_pay.legend = None
    c_pay.add_data(Reference(ws_pay, min_col=6, min_row=5, max_row=9), titles_from_data=True)
    c_pay.set_categories(Reference(ws_pay, min_col=1, min_row=6, max_row=9))
    c_pay.width = 14
    c_pay.height = 9
    ws_pay.add_chart(c_pay, "H14")
    _autofit_columns(ws_pay)
    _setup_sheet_views(ws_pay)

    # =========================================================================
    # SHEET 9: Data Quality (Flags + SciPy Statistical Summary)
    # =========================================================================
    _style_banner(ws_dq, "RapidoPulse — Non-Destructive Data Quality Register & SciPy Statistical Tests", GOVERNANCE_DISCLAIMER, max_col=9)
    _add_section_header(ws_dq, 4, "1. Non-Destructive Quality Flag Register (Zero Records Deleted)", max_col=8)

    dq_rows = [
        [
            r["issue_id"],
            r["severity"],
            r["quality_flag"],
            r["flagged_rows"],
            r["denominator_rows"],
            r["flagged_pct"] / 100.0,
            r["treatment"],
            r["description"],
        ]
        for r in metrics["data_quality_flags"]
    ]
    dq_end = _add_excel_table(
        ws_dq,
        "tbl_dq_flags",
        start_row=5,
        start_col=1,
        headers=["Issue ID", "Severity", "Quality Flag", "Flagged Rows", "Denominator", "Flagged %", "Treatment", "Audit Description"],
        rows=dq_rows,
        col_formats={3: FMT_INT, 4: FMT_INT, 5: FMT_PCT},
    )
    ws_dq.conditional_formatting.add(f"B6:B{dq_end}", CellIsRule(operator="equal", formula=['"Critical"'], fill=CRIT_FILL, font=FAIL_FONT))
    ws_dq.conditional_formatting.add(f"B6:B{dq_end}", CellIsRule(operator="equal", formula=['"High"'], fill=HIGH_FILL, font=BOLD_FONT))
    ws_dq.conditional_formatting.add(f"B6:B{dq_end}", CellIsRule(operator="equal", formula=['"Medium"'], fill=MED_FILL, font=BOLD_FONT))

    stat_start = dq_end + 3
    _add_section_header(ws_dq, stat_start - 1, "2. SciPy Statistical Hypothesis Test Register (alpha = 0.05)", max_col=8)
    stat_rows = [
        [
            t["test_id"],
            t["topic"],
            t["test_used"],
            t["sample_size"],
            t["statistic"],
            t["p_value"],
            t["decision"],
            t["interpretation"],
        ]
        for t in stats_results["hypothesis_tests"]
    ]
    _add_excel_table(
        ws_dq,
        "tbl_stat_tests",
        start_row=stat_start,
        start_col=1,
        headers=["Test ID", "Topic", "SciPy Test Used", "Sample N", "Test Statistic", "P-Value", "Decision", "Interpretation"],
        rows=stat_rows,
        col_formats={3: FMT_INT, 4: FMT_DEC4, 5: FMT_DEC4},
    )
    _autofit_columns(ws_dq, max_width=52)
    _setup_sheet_views(ws_dq)

    # =========================================================================
    # SHEET 1: Executive Summary (Live Cross-Sheet Formulas!)
    # =========================================================================
    _style_banner(
        ws_exec,
        "RapidoPulse — Phase 1 Executive Business Analytics Summary",
        GOVERNANCE_DISCLAIMER,
        max_col=7,
    )
    _add_section_header(ws_exec, 4, "1. Executive KPI Scorecard (Live Cross-Sheet Formulas)", max_col=5)

    kpi_rows = [
        ["Total Bookings (All Records)", "='Booking Overview'!B8", "All 50,000 rows retained (2024-06-17 to 2024-08-16)", "61 continuous calendar days"],
        ["Completed Bookings", "='Booking Overview'!B6", "ride_status = 'completed'", "All fare & payment records populated"],
        ["Cancelled Bookings", "='Booking Overview'!B7", "ride_status = 'cancelled'", "Null fares; literal 'nan' payment normalized"],
        ["Completion Rate", "='Booking Overview'!C6", "Completed / Total Bookings", "Consistent (~90%) across all 5 services"],
        ["Cancellation Rate", "='Booking Overview'!C7", "Cancelled / Total Bookings", "Uniform (~10%) across services (p=0.31)"],
        ["Total Recorded Fare (All Bookings)", "='Fare Analysis'!B10", "Assumed INR (all 50,000 rows)", "Equals Completed Gross Fare exactly"],
        ["Completed-Ride Gross Fare Value", "='Fare Analysis'!B8", "Assumed INR — NOT Rapido Net Revenue", "Base 95.44% + Misc 4.56%"],
        ["Cancelled-Booking Recorded Fare", "='Fare Analysis'!B9", "Assumed INR (cancelled rides only)", "Verified zero fare leakage on cancellations"],
        ["Average Completed-Ride Fare", "='Service Performance'!L11", "Completed Gross Fare / Completed Bookings", "Flat ~544-549 INR across all 5 services"],
        ["Passenger Mobility Gross Fare", "='Booking Overview'!G13", "bike + auto + cab economy + bike lite", "85.02% of gross booking value"],
        ["Parcel Logistics Gross Fare", "='Booking Overview'!G14", "parcel service only (segmented)", "14.98% of gross booking value"],
        ["Avg Completed Distance (km)", "='Service Performance'!M11", "Completed rides only", "Decoupled from fare (r = -0.0047)"],
        ["Avg Completed Duration (min)", "='Service Performance'!N11", "Completed rides only", "Decoupled from distance (r = +0.0089)"],
        ["Implausible Speed (>60 km/h) Share", "='Operational Analysis'!C27", "All 50,000 bookings flagged", "7,559 rides (retained via boolean flag)"],
    ]
    _add_excel_table(
        ws_exec,
        "tbl_exec_kpis",
        start_row=5,
        start_col=1,
        headers=["KPI Metric", "Value", "Calculation Filter / Definition", "Audit & Governance Context"],
        rows=kpi_rows,
    )
    # Apply per-row number formatting on Executive KPI values
    kpi_formats = {
        6: FMT_INT,
        7: FMT_INT,
        8: FMT_INT,
        9: FMT_PCT,
        10: FMT_PCT,
        11: FMT_INR,
        12: FMT_INR,
        13: FMT_INR,
        14: FMT_INR,
        15: FMT_INR,
        16: FMT_INR,
        17: FMT_DEC2,
        18: FMT_DEC2,
        19: FMT_PCT,
    }
    for row_idx, num_fmt in kpi_formats.items():
        cell = ws_exec.cell(row=row_idx, column=2)
        cell.number_format = num_fmt
        cell.font = BOLD_FONT

    _add_section_header(ws_exec, 22, "2. Automated Financial Reconciliation Controls (Live Formulas)", max_col=5)
    rec_rows = [
        ["Base + Misc vs Completed Gross Fare", "='Fare Analysis'!B6+'Fare Analysis'!B7", "='Fare Analysis'!B8", "=IF(ABS(B24-C24)<0.01,\"PASS\",\"FAIL\")"],
        ["All-Bookings Fare vs Completed Gross Fare", "='Fare Analysis'!B10", "='Fare Analysis'!B8", "=IF(ABS(B25-C25)<0.01,\"PASS\",\"FAIL\")"],
        ["Service Breakdown Sum vs Completed Gross Fare", "='Service Performance'!J11", "='Fare Analysis'!B8", "=IF(ABS(B26-C26)<0.01,\"PASS\",\"FAIL\")"],
        ["Payment Breakdown Sum vs Completed Gross Fare", "='Payment Analysis'!F11", "='Fare Analysis'!B8", "=IF(ABS(B27-C27)<0.01,\"PASS\",\"FAIL\")"],
        ["Monthly Breakdown Sum vs Completed Gross Fare", "='Temporal Analysis'!J9", "='Fare Analysis'!B8", "=IF(ABS(B28-C28)<0.01,\"PASS\",\"FAIL\")"],
    ]
    _add_excel_table(
        ws_exec,
        "tbl_exec_reconciliation",
        start_row=23,
        start_col=1,
        headers=["Reconciliation Control", "LHS Amount (INR)", "RHS Amount (INR)", "Control Status"],
        rows=rec_rows,
        col_formats={1: FMT_INR, 2: FMT_INR},
    )
    ws_exec.conditional_formatting.add(
        "D24:D28", CellIsRule(operator="equal", formula=['"PASS"'], fill=PASS_FILL, font=PASS_FONT)
    )
    ws_exec.conditional_formatting.add(
        "D24:D28", CellIsRule(operator="equal", formula=['"FAIL"'], fill=FAIL_FILL, font=FAIL_FONT)
    )

    c_exec = BarChart()
    c_exec.type = "bar"
    c_exec.title = "Completed Gross Booking Value by Service (Assumed INR)"
    c_exec.x_axis.title = "INR"
    c_exec.legend = None
    c_exec.add_data(Reference(ws_svc, min_col=10, min_row=5, max_row=10), titles_from_data=True)
    c_exec.set_categories(Reference(ws_svc, min_col=1, min_row=6, max_row=10))
    c_exec.width = 15
    c_exec.height = 10
    ws_exec.add_chart(c_exec, "F5")

    _autofit_columns(ws_exec, max_width=46)
    _setup_sheet_views(ws_exec)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path
