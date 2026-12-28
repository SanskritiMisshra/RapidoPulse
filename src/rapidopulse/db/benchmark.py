"""Pre-index vs post-index PostgreSQL EXPLAIN (ANALYZE, BUFFERS) benchmarking."""

from __future__ import annotations

import statistics
from typing import Any

from rapidopulse.db.config import DDL_DIR, VALIDATION_SQL_DIR, DatabaseSettings, connect_as, load_db_settings

CUSTOM_STAGING_INDEXES = [
    "staging.idx_staging_rides_date_status",
    "staging.idx_staging_rides_service_status",
    "staging.idx_staging_rides_base_localities",
    "staging.idx_staging_rides_payment_completed",
    "staging.idx_staging_rides_speed_anomaly",
]


def _parse_benchmark_queries() -> list[tuple[str, str]]:
    text = (VALIDATION_SQL_DIR / "03_benchmark_queries.sql").read_text(encoding="utf-8")
    queries: list[tuple[str, str]] = []
    blocks = text.split("-- Q")
    for block in blocks[1:]:
        lines = block.strip().splitlines()
        title = "Q" + lines[0].strip()
        sql_body = "\n".join(lines[1:]).strip().rstrip(";")
        queries.append((title, sql_body))
    return queries


def _extract_scan_nodes(plan: dict[str, Any]) -> list[str]:
    nodes: list[str] = []
    node_type = plan.get("Node Type", "")
    if "Scan" in node_type:
        idx = plan.get("Index Name")
        nodes.append(f"{node_type} ({idx})" if idx else node_type)
    for child in plan.get("Plans", []):
        nodes.extend(_extract_scan_nodes(child))
    return nodes


def _measure_queries(cfg: DatabaseSettings, iterations: int = 5) -> list[dict[str, Any]]:
    queries = _parse_benchmark_queries()
    results: list[dict[str, Any]] = []
    # VACUUM ANALYZE populates the visibility map so PostgreSQL can use Index Only Scans
    with connect_as("admin", cfg, autocommit=True) as vconn, vconn.cursor() as vcur:
        vcur.execute("VACUUM ANALYZE staging.rides_cleaned")
    with connect_as("admin", cfg) as conn:
        with conn.cursor() as cur:
            for title, sql_body in queries:
                exec_times: list[float] = []
                plan_times: list[float] = []
                scan_nodes: list[str] = []
                shared_hit = 0
                shared_read = 0
                for _ in range(iterations):
                    cur.execute(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {sql_body}")
                    plan_json = cur.fetchone()[0][0]
                    exec_times.append(float(plan_json["Execution Time"]))
                    plan_times.append(float(plan_json["Planning Time"]))
                    top_plan = plan_json["Plan"]
                    scan_nodes = _extract_scan_nodes(top_plan)
                    shared_hit = int(top_plan.get("Shared Hit Blocks", 0))
                    shared_read = int(top_plan.get("Shared Read Blocks", 0))
                results.append(
                    {
                        "query_name": title,
                        "median_exec_ms": round(statistics.median(exec_times), 3),
                        "min_exec_ms": round(min(exec_times), 3),
                        "max_exec_ms": round(max(exec_times), 3),
                        "median_plan_ms": round(statistics.median(plan_times), 3),
                        "scan_nodes": " | ".join(sorted(set(scan_nodes))),
                        "shared_hit_blocks": shared_hit,
                        "shared_read_blocks": shared_read,
                    }
                )
    return results


def run_index_benchmark(
    settings: DatabaseSettings | None = None,
    iterations: int = 5,
) -> dict[str, Any]:
    """Measure query plans and execution latency BEFORE and AFTER targeted index creation."""
    cfg = settings or load_db_settings()

    # 1. Drop custom non-PK staging indexes so pre-index measurement is clean
    with connect_as("admin", cfg) as conn:
        with conn.cursor() as cur:
            for idx_name in CUSTOM_STAGING_INDEXES:
                cur.execute(f"DROP INDEX IF EXISTS {idx_name}")
        conn.commit()

    before = _measure_queries(cfg, iterations=iterations)

    # 2. Apply justified targeted indexes and re-analyze
    with connect_as("admin", cfg) as conn:
        with conn.cursor() as cur:
            cur.execute((DDL_DIR / "05_create_indexes.sql").read_text(encoding="utf-8"))
        conn.commit()

    after = _measure_queries(cfg, iterations=iterations)

    # 3. Collect table & index storage footprints
    with connect_as("admin", cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    schemaname || '.' || relname AS object_name,
                    'table' AS object_type,
                    pg_relation_size(relid) AS heap_bytes,
                    pg_indexes_size(relid) AS indexes_bytes,
                    pg_total_relation_size(relid) AS total_bytes
                FROM pg_stat_user_tables
                WHERE schemaname IN ('raw', 'staging', 'audit')
                ORDER BY schemaname, relname
                """
            )
            tcols = [d.name for d in cur.description]
            table_sizes = [dict(zip(tcols, r)) for r in cur.fetchall()]

            cur.execute(
                """
                SELECT
                    schemaname || '.' || indexrelname AS index_name,
                    schemaname || '.' || relname AS table_name,
                    pg_relation_size(indexrelid) AS index_bytes
                FROM pg_stat_user_indexes
                WHERE schemaname IN ('raw', 'staging', 'audit')
                ORDER BY schemaname, relname, indexrelname
                """
            )
            icols = [d.name for d in cur.description]
            index_sizes = [dict(zip(icols, r)) for r in cur.fetchall()]

    comparison: list[dict[str, Any]] = []
    for b, a in zip(before, after):
        speedup = round(b["median_exec_ms"] / a["median_exec_ms"], 2) if a["median_exec_ms"] > 0 else None
        pct_change = (
            round(100.0 * (b["median_exec_ms"] - a["median_exec_ms"]) / b["median_exec_ms"], 1)
            if b["median_exec_ms"] > 0
            else 0.0
        )
        comparison.append(
            {
                "query_name": b["query_name"],
                "before_median_ms": b["median_exec_ms"],
                "after_median_ms": a["median_exec_ms"],
                "speedup_x": speedup,
                "latency_reduction_pct": pct_change,
                "before_plan": b["scan_nodes"],
                "after_plan": a["scan_nodes"],
                "before_shared_hits": b["shared_hit_blocks"],
                "after_shared_hits": a["shared_hit_blocks"],
            }
        )

    return {
        "iterations_per_query": iterations,
        "comparison": comparison,
        "table_sizes": table_sizes,
        "index_sizes": index_sizes,
    }
