"""Phase 1 tests: filtering, financial reconciliation, service classification, temporal, payment, and operational flags."""

from __future__ import annotations

from decimal import Decimal

import pandas as pd

from rapidopulse.eda.config import (
    PAYMENT_NOT_APPLICABLE_LABEL,
    PRIMARY_CSV_PATH,
    paise_to_decimal,
    to_paise,
)
from rapidopulse.eda.extracts import verify_phase0_raw_integrity


def test_completed_vs_cancelled_filtering_preserves_all_rows(
    enriched_rides: pd.DataFrame,
    phase1_metrics: dict,
) -> None:
    eo = phase1_metrics["executive_overview"]
    assert len(enriched_rides) == 50000
    assert eo["total_bookings"] == 50000
    assert eo["completed_bookings"] == 44964
    assert eo["cancelled_bookings"] == 5036
    assert eo["completed_bookings"] + eo["cancelled_bookings"] == eo["total_bookings"]
    assert abs(eo["completion_rate_pct"] + eo["cancellation_rate_pct"] - 100.0) < 1e-6


def test_three_way_financial_reconciliation_exact_paise(
    enriched_rides: pd.DataFrame,
    phase1_metrics: dict,
) -> None:
    # 1. Source CSV raw decimal sum vs Python integer-paise output
    raw_df = pd.read_csv(PRIMARY_CSV_PATH, dtype=str, keep_default_na=False)
    csv_total_paise = sum(p for v in raw_df["total_fare"] if (p := to_paise(v)) is not None)
    csv_base_paise = sum(p for v in raw_df["ride_charge"] if (p := to_paise(v)) is not None)
    csv_misc_paise = sum(p for v in raw_df["misc_charge"] if (p := to_paise(v)) is not None)

    eo = phase1_metrics["executive_overview"]
    rec = phase1_metrics["fare_analysis"]["reconciliation"]

    assert csv_total_paise == eo["completed_gross_fare_value_paise"]
    assert csv_base_paise == eo["completed_base_ride_charge_paise"]
    assert csv_misc_paise == eo["completed_misc_charge_paise"]

    # 2. Detailed fare components vs total fare (exact integer paise)
    assert csv_base_paise + csv_misc_paise == csv_total_paise
    assert rec["component_reconciles_exact"] is True
    assert rec["component_vs_total_diff_paise"] == 0
    assert rec["row_level_unreconciled_count"] == 0

    # 3. All-booking totals vs completed-only totals (cancelled fare == 0.00)
    assert rec["all_vs_completed_reconciles_exact"] is True
    assert eo["cancelled_booking_fare_paise"] == 0
    assert eo["total_recorded_fare_all_bookings_paise"] == eo["completed_gross_fare_value_paise"]
    assert paise_to_decimal(csv_total_paise) == Decimal("24612983.05")

    # Cross-dimension additive reconciliation (service, payment, monthly sums)
    svc_sum = sum(r["completed_gross_fare_paise"] for r in phase1_metrics["service_performance"]["by_service"])
    line_sum = sum(r["completed_gross_fare_paise"] for r in phase1_metrics["service_performance"]["by_service_line"])
    assert svc_sum == csv_total_paise
    assert line_sum == csv_total_paise


def test_service_classification_passenger_vs_parcel(
    enriched_rides: pd.DataFrame,
    phase1_metrics: dict,
) -> None:
    lines = {r["service_line"]: r for r in phase1_metrics["service_performance"]["by_service_line"]}
    assert set(lines.keys()) == {"Passenger Mobility", "Parcel Logistics"}
    assert lines["Passenger Mobility"]["total_bookings"] + lines["Parcel Logistics"]["total_bookings"] == 50000
    assert lines["Parcel Logistics"]["total_bookings"] == int((enriched_rides["services"] == "parcel").sum())
    assert lines["Parcel Logistics"]["total_bookings"] == 7459
    assert lines["Passenger Mobility"]["total_bookings"] == 42541


def test_date_boundaries_and_partial_month_handling(
    enriched_rides: pd.DataFrame,
    phase1_metrics: dict,
) -> None:
    eo = phase1_metrics["executive_overview"]
    assert eo["date_range"]["earliest_date"] == "2024-06-17"
    assert eo["date_range"]["latest_date"] == "2024-08-16"
    assert eo["date_range"]["distinct_dates"] == 61

    monthly = {r["year_month"]: r for r in phase1_metrics["temporal_analysis"]["monthly"]}
    assert monthly["2024-06"]["month_status"] == "Partial Month"
    assert monthly["2024-06"]["observed_days"] == 14
    assert monthly["2024-07"]["month_status"] == "Complete Month"
    assert monthly["2024-07"]["observed_days"] == 31
    assert monthly["2024-08"]["month_status"] == "Partial Month"
    assert monthly["2024-08"]["observed_days"] == 16
    assert sum(r["total_bookings"] for r in monthly.values()) == 50000

    # Verify weekday vs weekend normalization counts (45 weekdays vs 16 weekends)
    ww = {r["day_type"]: r for r in phase1_metrics["temporal_analysis"]["weekday_vs_weekend"]}
    assert ww["Weekday (Mon-Fri)"]["calendar_days"] == 45
    assert ww["Weekend (Sat-Sun)"]["calendar_days"] == 16
    assert ww["Weekday (Mon-Fri)"]["total_bookings"] + ww["Weekend (Sat-Sun)"]["total_bookings"] == 50000


def test_payment_null_normalization_and_absent_channels(
    enriched_rides: pd.DataFrame,
    phase1_metrics: dict,
) -> None:
    pay = phase1_metrics["payment_analysis"]
    audit = pay["missing_payment_audit"]
    assert audit["raw_literal_nan_rows"] == 5036
    assert audit["completed_missing_payment_rows"] == 0
    assert audit["cancelled_literal_nan_rows"] == 5036

    # No raw literal 'nan' remains in payment_method_clean
    assert (enriched_rides["payment_method_clean"].str.lower() == "nan").sum() == 0
    assert int((enriched_rides["payment_method_clean"] == PAYMENT_NOT_APPLICABLE_LABEL).sum()) == 5036

    absent = {r["expected_real_world_channel"]: r["observed_bookings"] for r in pay["absent_real_world_channels"]}
    assert absent["Cash"] == 0
    assert absent["Credit Card"] == 0
    assert absent["Debit Card"] == 0


def test_operational_speed_anomaly_and_self_loop_flags(
    enriched_rides: pd.DataFrame,
    phase1_metrics: dict,
) -> None:
    ac = phase1_metrics["operational_analysis"]["anomaly_counts"]
    assert ac["all_speed_gt_60_kmh"] == 7559
    assert ac["raw_self_loops"] == 4
    assert ac["cancelled_with_populated_telemetry"] == 5036
    assert int(enriched_rides["is_speed_implausible"].sum()) == ac["all_speed_implausible_total"]
    assert enriched_rides["source_base_locality"].nunique() == 152
    assert enriched_rides["destination_base_locality"].nunique() == 152


def test_phase0_raw_source_immutability_preserved() -> None:
    check = verify_phase0_raw_integrity()
    assert check["is_intact"] is True
    assert check["modified_files"] == []
    assert check["missing_files"] == []
