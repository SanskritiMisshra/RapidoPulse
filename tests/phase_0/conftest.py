"""Shared pytest fixtures for RapidoPulse Phase 0 audit tests."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from rapidopulse.config import RAW_PRIMARY_DIR
from rapidopulse.profiling.schema_audit import load_csv_dual_view


@pytest.fixture(scope="session")
def primary_csv_path() -> Path:
    path = RAW_PRIMARY_DIR / "rides_data.csv"
    assert path.exists(), f"Primary raw dataset missing at {path}"
    return path


@pytest.fixture(scope="session")
def primary_dual_view(primary_csv_path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    return load_csv_dual_view(primary_csv_path)
