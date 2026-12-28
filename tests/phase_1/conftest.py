"""Shared session fixtures for RapidoPulse Phase 1 tests."""

from __future__ import annotations

import pandas as pd
import pytest

from rapidopulse.eda.extracts import load_enriched_rides
from rapidopulse.eda.metrics import compute_all_phase1_metrics
from rapidopulse.eda.statistical_analysis import run_statistical_analysis


@pytest.fixture(scope="session")
def enriched_rides() -> pd.DataFrame:
    return load_enriched_rides()


@pytest.fixture(scope="session")
def phase1_metrics(enriched_rides: pd.DataFrame) -> dict:
    return compute_all_phase1_metrics(enriched_rides)


@pytest.fixture(scope="session")
def phase1_stats(enriched_rides: pd.DataFrame) -> dict:
    return run_statistical_analysis(enriched_rides)
