"""Configuration constants and deterministic paths for RapidoPulse."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
RAW_PRIMARY_DIR = RAW_DIR / "primary"
RAW_SECONDARY_DIR = RAW_DIR / "secondary"
INTERIM_DIR = DATA_DIR / "interim"
PROCESSED_DIR = DATA_DIR / "processed"

REPORTS_PHASE0_DIR = PROJECT_ROOT / "reports" / "phase_0"
ARTIFACTS_PHASE0_DIR = REPORTS_PHASE0_DIR / "artifacts"
CHARTS_PHASE0_DIR = REPORTS_PHASE0_DIR / "charts"

LITERAL_NULL_TOKENS: frozenset[str] = frozenset(
    {"", "null", "na", "n/a", "none", "nan", "nil", "-", "--", "missing", "unknown"}
)


def dump_deterministic_json(data: Any, path: Path) -> Path:
    """Write JSON deterministically with sorted keys and UTF-8 LF line endings."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False, default=str) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")
    return path
