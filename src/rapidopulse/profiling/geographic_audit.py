"""Geographic validation: location naming, OD matrix sparsity, synthetic suffixes, and coordinate check."""

from __future__ import annotations

import re
from typing import Any

import numpy as np
import pandas as pd


FICTIONAL_BANGALORE_SUFFIXES = (
    "Harbor",
    "Cove",
    "Dam",
    "Mews",
    "Cutting",
    "Cut",
    "Works",
    "Arc",
    "Pointe",
    "Vista",
    "Fields",
    "Ridge",
    "Pass",
    "Valley",
    "Alley",
    "Loop",
    "Track",
    "Close",
    "Viewpoint",
    "Terrace",
    "Plaza",
    "Court",
    "District",
    "Village",
    "Station",
    "Bridge",
    "Heights",
    "Lane",
    "Park",
    "Colony",
    "Layout",
    "Area",
    "Road",
    "Nagar",
)

STAGE_BLOCK_RE = re.compile(r"\b(\d+(?:st|nd|rd|th)\s+(?:Stage|Block|Phase|Cross|Main))\b", re.IGNORECASE)


def _extract_suffix_token(location: str) -> str:
    m = STAGE_BLOCK_RE.search(location)
    if m:
        return m.group(1)
    tokens = location.strip().split()
    return tokens[-1] if tokens else ""


def profile_geography(
    df_typed: pd.DataFrame,
    source_col: str = "source",
    dest_col: str = "destination",
    distance_col: str | None = "distance",
) -> dict[str, Any]:
    """Audit pickup/drop location names, OD combinations, same-location trips, and coordinate availability."""
    n_rows = int(len(df_typed))
    src = df_typed[source_col].dropna().astype(str)
    dst = df_typed[dest_col].dropna().astype(str)

    src_set = set(src.unique())
    dst_set = set(dst.unique())
    union_set = src_set | dst_set
    intersection_set = src_set & dst_set

    # Casing / whitespace normalization audit
    case_collisions_src = len(src_set) - len({s.strip().lower() for s in src_set})
    case_collisions_dst = len(dst_set) - len({s.strip().lower() for s in dst_set})
    ws_issues_src = int((src != src.str.strip()).sum())
    ws_issues_dst = int((dst != dst.str.strip()).sum())

    # Suffix analysis & synthetic non-Bangalore naming check
    all_locations = pd.Series(sorted(union_set))
    suffix_counts = all_locations.map(_extract_suffix_token).value_counts()
    landlocked_anomalies = ["Harbor", "Cove", "Dam", "Mews", "Cutting", "Cut", "Works", "Arc", "Pointe", "Ridge", "Pass", "Valley"]
    anomalous_loc_counts = {}
    for tok in landlocked_anomalies:
        pat = rf"\b{re.escape(tok)}$"
        matched_locs = int(all_locations.str.contains(pat, regex=True).sum())
        matched_src_rows = int(src.str.contains(pat, regex=True).sum())
        matched_dst_rows = int(dst.str.contains(pat, regex=True).sum())
        if matched_locs > 0:
            anomalous_loc_counts[tok] = {
                "distinct_locations": matched_locs,
                "source_rows": matched_src_rows,
                "destination_rows": matched_dst_rows,
            }

    # Route combinations & self-loop trips
    both_valid = df_typed[[source_col, dest_col]].dropna()
    same_od_mask = both_valid[source_col].astype(str) == both_valid[dest_col].astype(str)
    same_od_count = int(same_od_mask.sum())

    same_od_distance_stats = None
    if distance_col and distance_col in df_typed.columns and same_od_count > 0:
        d_same = df_typed.loc[both_valid.index[same_od_mask], distance_col].dropna().astype(float)
        if len(d_same) > 0:
            same_od_distance_stats = {
                "min_km": round(float(d_same.min()), 2),
                "median_km": round(float(d_same.median()), 2),
                "mean_km": round(float(d_same.mean()), 2),
                "max_km": round(float(d_same.max()), 2),
            }

    routes = both_valid[source_col].astype(str) + " -> " + both_valid[dest_col].astype(str)
    route_vc = routes.value_counts()
    top_routes = [
        {"route": str(r), "count": int(c)}
        for r, c in route_vc.head(15).items()
    ]
    top_sources = [
        {"location": str(loc), "count": int(c), "pct_of_rows": round(100.0 * int(c) / n_rows, 4)}
        for loc, c in src.value_counts().head(15).items()
    ]
    top_destinations = [
        {"location": str(loc), "count": int(c), "pct_of_rows": round(100.0 * int(c) / n_rows, 4)}
        for loc, c in dst.value_counts().head(15).items()
    ]

    # Repeat-route distance variance diagnostic: do identical OD pairs have consistent distances?
    repeat_route_consistency = None
    if distance_col and distance_col in df_typed.columns:
        tmp = pd.DataFrame(
            {"route": routes, "distance": df_typed.loc[both_valid.index, distance_col].astype(float)}
        ).dropna()
        grp = tmp.groupby("route")["distance"].agg(["count", "min", "max", "mean", "std"])
        multi = grp[grp["count"] >= 2].copy()
        if len(multi) > 0:
            multi["range_km"] = multi["max"] - multi["min"]
            repeat_route_consistency = {
                "routes_with_2plus_rides": int(len(multi)),
                "mean_within_route_distance_std_km": round(float(multi["std"].mean()), 2),
                "mean_within_route_distance_range_km": round(float(multi["range_km"].mean()), 2),
                "max_within_route_distance_range_km": round(float(multi["range_km"].max()), 2),
                "sample_inconsistent_routes": [
                    {
                        "route": str(idx),
                        "rides": int(row["count"]),
                        "min_km": round(float(row["min"]), 2),
                        "max_km": round(float(row["max"]), 2),
                        "range_km": round(float(row["range_km"]), 2),
                    }
                    for idx, row in multi.sort_values(["range_km", "count"], ascending=False).head(5).iterrows()
                ],
            }

    # Check if coordinate columns exist anywhere in dataframe
    coord_keywords = ("lat", "lon", "lng", "latitude", "longitude", "coord", "geom", "wkt", "h3", "geohash")
    coord_cols = [
        c for c in df_typed.columns if any(k in c.lower() for k in coord_keywords)
    ]

    # Count distribution of location frequency (test uniformity across locations)
    src_vc = src.value_counts()
    dst_vc = dst.value_counts()

    return {
        "row_count": n_rows,
        "distinct_pickup_locations": int(len(src_set)),
        "distinct_drop_locations": int(len(dst_set)),
        "distinct_total_locations_union": int(len(union_set)),
        "shared_pickup_and_drop_locations": int(len(intersection_set)),
        "pickup_only_locations": int(len(src_set - dst_set)),
        "drop_only_locations": int(len(dst_set - src_set)),
        "source_case_collisions": int(case_collisions_src),
        "destination_case_collisions": int(case_collisions_dst),
        "source_whitespace_issues": ws_issues_src,
        "destination_whitespace_issues": ws_issues_dst,
        "pickup_frequency_stats": {
            "min": int(src_vc.min()),
            "median": round(float(src_vc.median()), 2),
            "mean": round(float(src_vc.mean()), 2),
            "max": int(src_vc.max()),
        },
        "drop_frequency_stats": {
            "min": int(dst_vc.min()),
            "median": round(float(dst_vc.median()), 2),
            "mean": round(float(dst_vc.mean()), 2),
            "max": int(dst_vc.max()),
        },
        "distinct_od_routes": int(len(route_vc)),
        "theoretical_max_od_pairs": int(len(src_set) * len(dst_set)),
        "routes_appearing_once": int((route_vc == 1).sum()),
        "routes_appearing_once_pct": round(100.0 * int((route_vc == 1).sum()) / len(route_vc), 2),
        "max_rides_on_single_route": int(route_vc.max()),
        "same_source_and_destination_count": same_od_count,
        "same_source_and_destination_pct": round(100.0 * same_od_count / n_rows, 4) if n_rows else 0.0,
        "same_od_distance_stats": same_od_distance_stats,
        "top_pickup_locations": top_sources,
        "top_drop_locations": top_destinations,
        "top_routes": top_routes,
        "top_location_suffixes": {str(k): int(v) for k, v in suffix_counts.head(20).items()},
        "non_bangalore_synthetic_suffix_evidence": anomalous_loc_counts,
        "repeat_route_distance_consistency": repeat_route_consistency,
        "coordinate_columns_present": coord_cols,
        "has_coordinates": bool(coord_cols),
        "external_geocoding_required": not bool(coord_cols),
    }
