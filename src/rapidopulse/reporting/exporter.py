"""Deterministic machine-readable JSON and CSV artifact export for Phase 0."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from rapidopulse.config import dump_deterministic_json


def _write_csv(df: pd.DataFrame, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, lineterminator="\n")
    return path


def export_phase0_artifacts(
    audit_bundle: dict[str, Any],
    raw_manifest: dict[str, Any],
    secondary_audit: dict[str, Any] | None,
    artifacts_dir: Path,
) -> list[Path]:
    """Write deterministic JSON and CSV outputs for all Phase 0 audit domains."""
    written: list[Path] = []
    artifacts_dir.mkdir(parents=True, exist_ok=True)

    written.append(dump_deterministic_json(audit_bundle, artifacts_dir / "phase0_primary_audit.json"))
    written.append(dump_deterministic_json(raw_manifest, artifacts_dir / "raw_integrity_manifest.json"))
    if secondary_audit is not None:
        written.append(
            dump_deterministic_json(secondary_audit, artifacts_dir / "phase0_secondary_audit.json")
        )

    # 1. File inventory CSV (primary + secondary separated by dataset_role)
    inv_rows = []
    for f in audit_bundle["file_audit"]["files"]:
        inv_rows.append(
            {
                "dataset_role": "primary",
                "file_name": f["file_name"],
                "relative_path": f["relative_path"],
                "format": f["format"],
                "size_bytes": f["size_bytes"],
                "size_mb": f["size_mb"],
                "row_count": f["row_count"],
                "column_count": f["column_count"],
                "encoding": f["encoding"],
                "delimiter": repr(f["delimiter"]) if f["delimiter"] is not None else "",
                "line_ending": f["line_ending"] or "",
                "sheet_names": ";".join(f["sheet_names"]) if f["sheet_names"] else "",
                "sha256": f["sha256"],
                "read_errors": ";".join(f["read_errors"]),
            }
        )
    if secondary_audit is not None:
        f = secondary_audit["file_info"]
        inv_rows.append(
            {
                "dataset_role": "secondary_reference",
                "file_name": f["file_name"],
                "relative_path": f["relative_path"],
                "format": f["format"],
                "size_bytes": f["size_bytes"],
                "size_mb": f["size_mb"],
                "row_count": f["row_count"],
                "column_count": f["column_count"],
                "encoding": f["encoding"] or "",
                "delimiter": "",
                "line_ending": "",
                "sheet_names": ";".join(f["sheet_names"]) if f["sheet_names"] else "",
                "sha256": f["sha256"],
                "read_errors": ";".join(f["read_errors"]),
            }
        )
    written.append(_write_csv(pd.DataFrame(inv_rows), artifacts_dir / "file_inventory.csv"))

    # 2. Schema profile CSV
    schema_rows = []
    for c in audit_bundle["schema_audit"]["columns"]:
        ns = c["numeric_summary"] or {}
        schema_rows.append(
            {
                "column_name": c["column_name"],
                "pandas_dtype": c["pandas_dtype"],
                "semantic_role": c["semantic_role"],
                "row_count": c["row_count"],
                "pandas_null_count": c["pandas_null_count"],
                "pandas_null_pct": c["pandas_null_pct"],
                "raw_empty_string_count": c["raw_empty_string_count"],
                "raw_literal_null_token_count": c["raw_literal_null_token_count"],
                "distinct_non_null_count": c["distinct_non_null_count"],
                "uniqueness_ratio": c["uniqueness_ratio"],
                "min": ns.get("min", ""),
                "median": ns.get("median", ""),
                "mean": ns.get("mean", ""),
                "max": ns.get("max", ""),
                "unit_or_currency_assumption": c["unit_or_currency_assumption"],
            }
        )
    written.append(_write_csv(pd.DataFrame(schema_rows), artifacts_dir / "schema_profile.csv"))

    # 3. Financial by service CSV
    written.append(
        _write_csv(
            pd.DataFrame(audit_bundle["financial_audit"]["by_service"]),
            artifacts_dir / "financial_by_service.csv",
        )
    )

    # 4. Financial by payment method CSV
    written.append(
        _write_csv(
            pd.DataFrame(audit_bundle["financial_audit"]["by_payment_method"]),
            artifacts_dir / "financial_by_payment_method.csv",
        )
    )

    # 5. Daily volume CSV
    daily_rows = [
        {"date": d, "ride_count": c}
        for d, c in sorted(audit_bundle["temporal_audit"]["daily_counts"].items())
    ]
    written.append(_write_csv(pd.DataFrame(daily_rows), artifacts_dir / "temporal_daily_volume.csv"))

    # 6. Hourly distribution CSV
    hourly_rows = [
        {"hour": h, "ride_count": v["ride_count"], "pct_of_valid": v["pct_of_valid"]}
        for h, v in sorted(audit_bundle["temporal_audit"]["time_audit"]["hourly_distribution"].items())
    ]
    written.append(_write_csv(pd.DataFrame(hourly_rows), artifacts_dir / "temporal_hourly_distribution.csv"))

    # 7. Data quality findings register CSV
    dq = audit_bundle["quality_audit"]
    fin = audit_bundle["financial_audit"]
    geo = audit_bundle["geographic_audit"]
    temp = audit_bundle["temporal_audit"]

    dq_issues = [
        {
            "issue_id": "DQ-001",
            "severity": "Critical",
            "category": "Synthetic Generation / Provenance",
            "affected_columns": "time",
            "affected_rows": temp["time_audit"]["rows_with_fractional_seconds"],
            "evidence": (
                f"All {temp['time_audit']['rows_with_fractional_seconds']} rows carry fractional seconds "
                f"clustered into only {temp['time_audit']['distinct_microsecond_suffixes']} discrete microsecond "
                f"suffixes (~15.6 ms Windows timer ticks, e.g., .{list(temp['time_audit']['top_microsecond_suffixes'].keys())[0]} "
                f"shared by {list(temp['time_audit']['top_microsecond_suffixes'].values())[0]} rows)."
            ),
            "proposed_treatment": "Document dataset as synthetic; truncate/standardize to HH:MM:SS in staging while preserving raw CSV immutable.",
        },
        {
            "issue_id": "DQ-002",
            "severity": "Critical",
            "category": "Economic Decoupling",
            "affected_columns": "ride_charge, total_fare, distance, duration, services",
            "affected_rows": fin["overall_plausibility"]["completed_valid_rows"],
            "evidence": (
                f"Completed total_fare vs distance Pearson r = "
                f"{fin['overall_plausibility']['total_fare_vs_distance_pearson_r']}; "
                f"total_fare vs duration r = {fin['overall_plausibility']['total_fare_vs_duration_pearson_r']}; "
                f"identical mean fares across bike, bike lite, auto, cab economy, and parcel."
            ),
            "proposed_treatment": "Flag in governance layer; prohibit pricing elasticity, unit-economics, or real-world fare benchmarking claims.",
        },
        {
            "issue_id": "DQ-003",
            "severity": "High",
            "category": "Physical / Kinematic Implausibility",
            "affected_columns": "distance, duration",
            "affected_rows": dq["kinematic_plausibility"]["rows_speed_gt_60_kmh"],
            "evidence": (
                f"{dq['kinematic_plausibility']['rows_speed_gt_60_kmh']} rides "
                f"({dq['kinematic_plausibility']['rows_speed_gt_60_kmh_pct']}%) imply avg speed > 60 km/h "
                f"(max {dq['kinematic_plausibility']['max_speed_kmh']} km/h); distance-duration r = "
                f"{dq['kinematic_plausibility']['distance_duration_pearson_r']}."
            ),
            "proposed_treatment": "Retain rows with boolean flag `is_kinematically_implausible` rather than deleting; expose filter toggle in BI.",
        },
        {
            "issue_id": "DQ-004",
            "severity": "High",
            "category": "Cancelled Ride Telemetry Contradiction",
            "affected_columns": "ride_status, distance, duration",
            "affected_rows": dq["cross_field_rules"]["cancelled_with_non_null_distance"],
            "evidence": (
                f"All {dq['cross_field_rules']['cancelled_rows']} cancelled rides retain populated distance "
                f"(1-50 km) and duration (10-120 min) despite never completing."
            ),
            "proposed_treatment": "Treat distance/duration on cancelled rows as quoted/estimated or filter strictly to ride_status='completed' for operational distance/duration KPIs.",
        },
        {
            "issue_id": "DQ-005",
            "severity": "High",
            "category": "Geographic Validity / Non-Geocodable Names",
            "affected_columns": "source, destination",
            "affected_rows": geo["row_count"],
            "evidence": (
                f"{geo['distinct_total_locations_union']} distinct synthetic location names with fictional "
                f"non-Bangalore suffixes (Harbor, Cove, Dam, Mews, Cutting); "
                f"{geo['same_source_and_destination_count']} self-loop trips; no lat/lon coordinates."
            ),
            "proposed_treatment": "Parse base Bangalore locality where needed for exploratory grouping; never fabricate coordinates; document geocoding limitation.",
        },
        {
            "issue_id": "DQ-006",
            "severity": "Medium",
            "category": "Literal Null String Encoding",
            "affected_columns": "payment_method",
            "affected_rows": dq["missingness_by_column"]["payment_method"]["raw_literal_null_count"],
            "evidence": (
                f"{dq['missingness_by_column']['payment_method']['raw_literal_null_count']} cancelled rows "
                f"encode missing payment_method as literal string 'nan' while fare fields use empty string ''."
            ),
            "proposed_treatment": "Normalize literal 'nan' to SQL NULL in ETL staging layer; label as 'Not Applicable (Cancelled)' in BI dimensions.",
        },
        {
            "issue_id": "DQ-007",
            "severity": "Low",
            "category": "IEEE 754 Floating-Point Precision Drift",
            "affected_columns": "total_fare",
            "affected_rows": dq["float_precision_artifacts"]["total_fare"]["rows_with_gt_2_decimal_places"],
            "evidence": (
                f"{dq['float_precision_artifacts']['total_fare']['rows_with_gt_2_decimal_places']} rows "
                f"serialize total_fare with >2 decimal places (e.g., 364.34999999999997)."
            ),
            "proposed_treatment": "Cast monetary fields to DECIMAL(12,2) / NUMERIC(12,2) in PostgreSQL and verify reconciliation within 0.01.",
        },
        {
            "issue_id": "DQ-008",
            "severity": "Medium",
            "category": "Flat Temporal Uniformity (No Peak / Seasonality)",
            "affected_columns": "date, time",
            "affected_rows": temp["row_count"],
            "evidence": (
                f"Hourly chi2={temp['time_audit']['hourly_uniformity_chi2']['chi2']} "
                f"(p={temp['time_audit']['hourly_uniformity_chi2']['p_value']}); "
                f"commute/overnight ratio={temp['time_audit']['commute_vs_overnight_hourly_avg']['ratio_commute_to_overnight']}; "
                f"only {temp['distinct_dates_count']} distinct dates (2 partial + 1 full calendar month)."
            ),
            "proposed_treatment": "Support structural hourly/DOW reporting with explicit synthetic-uniformity caveat; prohibit seasonal or annual demand claims.",
        },
    ]
    written.append(_write_csv(pd.DataFrame(dq_issues), artifacts_dir / "data_quality_issues.csv"))

    # 8. Business feasibility matrix CSV
    feasibility_rows = [
        {
            "kpi_number": 1,
            "business_domain": "Ride volume analysis",
            "classification": "Supported with limitations",
            "required_fields": "ride_id, date, time, ride_status",
            "available_fields": "ride_id, date, time, ride_status",
            "key_limitations": "50,000 unique rides over 61 calendar days (2024-06-17 to 2024-08-16); synthetic uniform daily generation (~820/day, chi2 p=0.866) means volume trends reflect simulation mechanics rather than real Bangalore demand.",
        },
        {
            "kpi_number": 2,
            "business_domain": "Service category performance",
            "classification": "Supported with limitations",
            "required_fields": "services, ride_status, total_fare, distance, duration",
            "available_fields": "services, ride_status, total_fare, distance, duration",
            "key_limitations": "All 5 categories present (bike, auto, cab economy, parcel, bike lite) at fixed synthetic weights; however fares, distances, durations, and cancellation rates are statistically identical across services.",
        },
        {
            "kpi_number": 3,
            "business_domain": "Revenue and fare analysis",
            "classification": "Supported with limitations",
            "required_fields": "ride_charge, misc_charge, total_fare, ride_status, commission/take_rate, currency",
            "available_fields": "ride_charge, misc_charge, total_fare, ride_status",
            "key_limitations": "Supports Gross Completed Booking Value / Gross Fare Value only. No commission, take rate, driver payout, GST, or promo fields exist; cannot compute Rapido net revenue. Fare is decoupled from distance and service type.",
        },
        {
            "kpi_number": 4,
            "business_domain": "Pickup and destination analysis",
            "classification": "Supported with limitations",
            "required_fields": "source, destination",
            "available_fields": "source, destination",
            "key_limitations": "Text labels exist, but high cardinality of synthetic locality+suffix combinations (including fictional 'Harbor'/'Cove'/'Dam') produces extreme OD sparsity and ~99% single-occurrence routes.",
        },
        {
            "kpi_number": 5,
            "business_domain": "Ride distance analysis",
            "classification": "Supported with limitations",
            "required_fields": "distance, ride_status, services",
            "available_fields": "distance, ride_status, services",
            "key_limitations": "Populated for all 50,000 rows including cancelled rides; uniform 1-50 km distribution decoupled from OD route pair, duration, and fare.",
        },
        {
            "kpi_number": 6,
            "business_domain": "Ride duration analysis",
            "classification": "Supported with limitations",
            "required_fields": "duration, ride_status, services",
            "available_fields": "duration, ride_status, services",
            "key_limitations": "Populated for all 50,000 rows including cancelled rides; uniform 10-120 min integer distribution decoupled from distance (producing physically impossible speeds > 60 km/h).",
        },
        {
            "kpi_number": 7,
            "business_domain": "Peak-hour analysis",
            "classification": "Supported with limitations",
            "required_fields": "time, date, ride_status",
            "available_fields": "time, date, ride_status",
            "key_limitations": "Timestamps parse cleanly into 24 hourly buckets, so pipeline/BI mechanics work, but hourly distribution is statistically uniform (chi2=23.10, p=0.455; no morning/evening rush-hour peaks) and all times carry 49 discrete Windows timer-tick microsecond suffixes.",
        },
        {
            "kpi_number": 8,
            "business_domain": "Payment analysis",
            "classification": "Supported with limitations",
            "required_fields": "payment_method, total_fare, ride_status",
            "available_fields": "payment_method, total_fare, ride_status",
            "key_limitations": "Covers 4 digital payment methods (Amazon Pay, GPay, Paytm, QR scan) on completed rides only; Cash, Credit/Debit Card, and Rapido Wallet are absent; cancelled rows store literal 'nan'.",
        },
        {
            "kpi_number": 9,
            "business_domain": "Cancellation analysis",
            "classification": "Supported with limitations",
            "required_fields": "ride_status, cancellation_actor, cancellation_reason, cancellation_timestamp",
            "available_fields": "ride_status",
            "key_limitations": "Only overall cancellation count/rate (by service/date/hour) is supported. No actor attribution (customer vs driver vs no-driver), no cancellation reason codes, and no cancellation timestamp or fee exist.",
        },
        {
            "kpi_number": 10,
            "business_domain": "Driver performance",
            "classification": "Unsupported",
            "required_fields": "driver_id, driver_rating, acceptance_rate, driver_cancellations, arrival_tat",
            "available_fields": "None",
            "key_limitations": "Zero driver identifiers, ratings, turnaround times, or driver-attributed cancellation fields exist in the primary dataset.",
        },
        {
            "kpi_number": 11,
            "business_domain": "Customer behaviour",
            "classification": "Unsupported",
            "required_fields": "customer_id, customer_rating, repeat_booking_history, signup_cohort",
            "available_fields": "None",
            "key_limitations": "Zero customer identifiers or customer attributes exist; impossible to compute retention, repeat frequency, LTV, churn, or cohort behavior.",
        },
        {
            "kpi_number": 12,
            "business_domain": "Geographic hotspot analysis",
            "classification": "Unsupported",
            "required_fields": "pickup_lat, pickup_lon, drop_lat, drop_lon (or valid geocodable zones)",
            "available_fields": "source, destination (synthetic text strings only)",
            "key_limitations": "No latitude/longitude coordinates exist, and text names contain fictional suffixes ('Harbor', 'Cove', 'Dam', 'Mews') that fail real-world geocoding without lossy base-area stripping.",
        },
    ]
    written.append(
        _write_csv(pd.DataFrame(feasibility_rows), artifacts_dir / "business_feasibility_matrix.csv")
    )

    return written
