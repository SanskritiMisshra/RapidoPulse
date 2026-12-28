"""Phase 1 configuration, financial precision helpers, and governance constants."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

from rapidopulse.config import (
    ARTIFACTS_PHASE0_DIR,
    PROJECT_ROOT,
    RAW_DIR,
    RAW_PRIMARY_DIR,
    dump_deterministic_json,
)

REPORTS_PHASE1_DIR = PROJECT_ROOT / "reports" / "phase_1"
ARTIFACTS_PHASE1_DIR = REPORTS_PHASE1_DIR / "artifacts"
CHARTS_PHASE1_DIR = REPORTS_PHASE1_DIR / "charts"
EXCEL_DIR = PROJECT_ROOT / "excel"
EXCEL_WORKBOOK_PATH = EXCEL_DIR / "RapidoPulse_Business_Analytics.xlsx"
NOTEBOOK_PATH = PROJECT_ROOT / "notebooks" / "01_business_eda.ipynb"
PRIMARY_CSV_PATH = RAW_PRIMARY_DIR / "rides_data.csv"
RAW_MANIFEST_PATH = ARTIFACTS_PHASE0_DIR / "raw_integrity_manifest.json"

# Service taxonomy separating passenger mobility from parcel logistics
PASSENGER_SERVICES: frozenset[str] = frozenset({"bike", "bike lite", "auto", "cab economy"})
LOGISTICS_SERVICES: frozenset[str] = frozenset({"parcel"})
SERVICE_ORDER: tuple[str, ...] = ("bike", "auto", "cab economy", "parcel", "bike lite")

# Payment rails observed vs notably absent in Bangalore mobility
OBSERVED_PAYMENT_METHODS: tuple[str, ...] = ("Paytm", "GPay", "Amazon Pay", "QR scan")
ABSENT_REAL_WORLD_PAYMENT_METHODS: tuple[str, ...] = ("Cash", "Credit Card", "Debit Card", "Rapido Wallet")
PAYMENT_NOT_APPLICABLE_LABEL = "Not Applicable (Cancelled)"

# Calendar constants
COMPLETE_CALENDAR_MONTHS: frozenset[str] = frozenset({"2024-07"})
PARTIAL_CALENDAR_MONTHS: frozenset[str] = frozenset({"2024-06", "2024-08"})
DOW_ORDER: tuple[str, ...] = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)
DAY_PART_ORDER: tuple[str, ...] = (
    "Late Night (00-05)",
    "Morning (06-11)",
    "Afternoon (12-17)",
    "Evening (18-23)",
)

# Operational plausibility thresholds
SPEED_HIGH_KMH = 60.0
SPEED_EXTREME_KMH = 100.0
SPEED_LOW_KMH = 3.0
FARE_PER_KM_HIGH = 100.0
FARE_PER_KM_LOW = 5.0

# Non-Bangalore synthetic suffixes verified in Phase 0
FICTIONAL_NON_BANGALORE_SUFFIXES: frozenset[str] = frozenset(
    {
        "Harbor",
        "Pier",
        "Quay",
        "Bay",
        "Cove",
        "Dam",
        "Mews",
        "Cutting",
        "Cut",
        "Works",
        "Arc",
        "Pointe",
        "Ridge",
        "Pass",
        "Valley",
        "Quarry",
        "Esplanade",
        "Promenade",
        "Alcove",
        "Depot",
        "Landing",
    }
)

GOVERNANCE_DISCLAIMER = (
    "GOVERNANCE NOTICE: Primary dataset (rides_data.csv, MIT License) is a verified synthetic "
    "Bangalore Rapido-themed dataset (50,000 rows, 2024-06-17 to 2024-08-16). Gross completed "
    "fares represent Gross Completed Booking Value (Assumed INR), NOT Rapido net revenue."
)

_TWO_DP = Decimal("0.01")


def to_paise(value: Any) -> int | None:
    """Convert a numeric or numeric-string INR amount into exact integer paise (1 INR = 100 paise)."""
    if value is None:
        return None
    text = str(value).strip()
    if text == "" or text.lower() in {"nan", "none", "null", "na"}:
        return None
    dec = Decimal(text).quantize(_TWO_DP, rounding=ROUND_HALF_UP)
    return int(dec * 100)


def paise_to_decimal(paise: int) -> Decimal:
    """Convert integer paise to exact Decimal INR with 2 decimal places."""
    return (Decimal(int(paise)) / Decimal(100)).quantize(_TWO_DP, rounding=ROUND_HALF_UP)


def paise_to_float(paise: int) -> float:
    """Convert integer paise to standard 2dp float for JSON/CSV/Excel numeric cells."""
    return float(paise_to_decimal(paise))


__all__ = [
    "ABSENT_REAL_WORLD_PAYMENT_METHODS",
    "ARTIFACTS_PHASE1_DIR",
    "CHARTS_PHASE1_DIR",
    "COMPLETE_CALENDAR_MONTHS",
    "DAY_PART_ORDER",
    "DOW_ORDER",
    "EXCEL_DIR",
    "EXCEL_WORKBOOK_PATH",
    "FARE_PER_KM_HIGH",
    "FARE_PER_KM_LOW",
    "FICTIONAL_NON_BANGALORE_SUFFIXES",
    "GOVERNANCE_DISCLAIMER",
    "LOGISTICS_SERVICES",
    "NOTEBOOK_PATH",
    "OBSERVED_PAYMENT_METHODS",
    "PARTIAL_CALENDAR_MONTHS",
    "PASSENGER_SERVICES",
    "PAYMENT_NOT_APPLICABLE_LABEL",
    "PRIMARY_CSV_PATH",
    "PROJECT_ROOT",
    "RAW_DIR",
    "RAW_MANIFEST_PATH",
    "REPORTS_PHASE1_DIR",
    "SERVICE_ORDER",
    "SPEED_EXTREME_KMH",
    "SPEED_HIGH_KMH",
    "SPEED_LOW_KMH",
    "dump_deterministic_json",
    "paise_to_decimal",
    "paise_to_float",
    "to_paise",
]
