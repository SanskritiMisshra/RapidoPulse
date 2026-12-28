"""Phase 1 tests: SciPy statistical tests, deterministic exports, Excel workbook integrity, and notebook."""

from __future__ import annotations

from pathlib import Path

import openpyxl

from rapidopulse.eda.config import EXCEL_WORKBOOK_PATH
from rapidopulse.eda.extracts import verify_phase0_raw_integrity
from rapidopulse.eda.run_phase1 import export_phase1_artifacts

EXPECTED_EXCEL_SHEETS = [
    "Executive Summary",
    "Booking Overview",
    "Service Performance",
    "Fare Analysis",
    "Temporal Analysis",
    "Location Analysis",
    "Operational Analysis",
    "Payment Analysis",
    "Data Quality",
]

EXCEL_ERROR_TOKENS = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!")


def test_scipy_statistical_tests_structure_and_findings(phase1_stats: dict) -> None:
    assert phase1_stats["test_count"] >= 12
    by_id = {t["test_id"]: t for t in phase1_stats["hypothesis_tests"]}

    # Every test must document all required scientific audit fields
    required_keys = {
        "test_used",
        "null_hypothesis",
        "alternative_hypothesis",
        "statistic",
        "p_value",
        "interpretation",
        "synthetic_data_limitation",
    }
    for test_rec in phase1_stats["hypothesis_tests"]:
        assert required_keys.issubset(test_rec.keys())
        assert 0.0 <= float(test_rec["p_value"]) <= 1.0

    # Key empirical verifications
    assert abs(by_id["STAT-01"]["statistic"]) < 0.02  # Fare vs distance near zero
    assert by_id["STAT-10"]["p_value"] > 0.05  # Hourly uniformity not rejected
    assert by_id["STAT-11"]["p_value"] > 0.05  # Daily uniformity not rejected
    assert by_id["STAT-05"]["p_value"] > 0.05  # No fare diff across services


def test_deterministic_phase1_artifact_exports(
    phase1_metrics: dict,
    phase1_stats: dict,
    tmp_path: Path,
) -> None:
    integrity = verify_phase0_raw_integrity()
    dir_a = tmp_path / "run_a"
    dir_b = tmp_path / "run_b"

    files_a = export_phase1_artifacts(phase1_metrics, phase1_stats, integrity, dir_a)
    files_b = export_phase1_artifacts(phase1_metrics, phase1_stats, integrity, dir_b)

    assert [p.name for p in files_a] == [p.name for p in files_b]
    for pa, pb in zip(files_a, files_b):
        assert pa.read_bytes() == pb.read_bytes(), f"Non-deterministic artifact output: {pa.name}"


def test_excel_workbook_structure_tables_formulas_charts_and_no_errors() -> None:
    assert EXCEL_WORKBOOK_PATH.exists(), f"Missing Excel deliverable: {EXCEL_WORKBOOK_PATH}"
    wb = openpyxl.load_workbook(EXCEL_WORKBOOK_PATH, data_only=False)

    assert wb.sheetnames == EXPECTED_EXCEL_SHEETS

    table_names: list[str] = []
    formula_count = 0
    chart_count = 0
    cf_rule_count = 0

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        assert ws.max_row < 500, f"Sheet {sheet_name} appears to contain raw row dump ({ws.max_row} rows)"
        table_names.extend(ws.tables.keys())
        chart_count += len(ws._charts)
        cf_rule_count += len(ws.conditional_formatting)

        for row in ws.iter_rows(values_only=True):
            for val in row:
                if isinstance(val, str):
                    if val.startswith("="):
                        formula_count += 1
                    for err_tok in EXCEL_ERROR_TOKENS:
                        assert err_tok not in val, f"Formula error {err_tok} found on sheet {sheet_name}: {val}"

    wb.close()

    # Structural quality assertions
    assert len(table_names) == len(set(table_names)), "Duplicate Excel Table names detected"
    assert len(table_names) >= 15
    assert formula_count >= 120
    assert chart_count >= 7
    assert cf_rule_count >= 5


def test_business_eda_notebook_is_executed_without_errors() -> None:
    import json

    from rapidopulse.eda.config import NOTEBOOK_PATH

    assert NOTEBOOK_PATH.exists(), f"Missing Phase 1 notebook: {NOTEBOOK_PATH}"
    nb = json.loads(NOTEBOOK_PATH.read_text(encoding="utf-8"))
    code_cells = [c for c in nb["cells"] if c.get("cell_type") == "code"]
    assert len(code_cells) >= 8
    for idx, cell in enumerate(code_cells):
        assert cell.get("execution_count") is not None, f"Code cell {idx} was not executed"
        for out in cell.get("outputs", []):
            assert out.get("output_type") != "error", f"Notebook cell {idx} produced error: {out}"

