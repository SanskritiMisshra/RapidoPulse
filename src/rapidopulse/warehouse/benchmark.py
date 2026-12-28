"""Pre-index vs post-index EXPLAIN (ANALYZE, BUFFERS) benchmarking for the Phase 3 star schema."""

from __future__ import annotations

import statistics
from typing import Any

from rapidopulse.db.config import DatabaseSettings, connect_as, load_db_settings
from rapidopulse.warehouse.build import PHASE3_DDL_DIR
from rapidopulse.warehouse.validate import ANALYTICS_TABLES, PHASE3_VAL_DIR

CUSTOM_ANALYTICS_INDEXES = [
    "analytics.idx_fact_rides_date_status",
    "analytics.idx_fact_rides_service_status",
    "analytics.idx_fact_rides_payment_completed",
    "analytics.idx_fact_rides_pickup_loc",
    "analytics.idx_fact_rides_drop_loc",
    "analytics.idx_fact_rides_time_key",
    "analytics.idx_fact_rides_speed_anomaly",
    "analytics.idx_dim_location_base_locality",
]


def _parse_analytics_benchmarks() -> list[tuple[str, str]]:
    text = (PHASE3_VAL_DIR / "03_analytics_benchmark_queries.sql").read_text(encoding="utf-8")
    queries: list[tuple[str, str]] = []
    for block in text.split("-- AQ")[1:]:
        lines = block.strip().splitlines()
        title = "AQ" + lines[0].strip()
        sql_body = "\n".join(lines[1:]).strip().rstrip(";")
        queries.append((title, sql_body))
    return queries


def _extract_scan_nodes(plan: dict[str, Any]) -> list[str]:
    nodes: list[str] = []
    ntype = plan.get("Node Type", "")
    if "Scan" in ntype:
        idx = plan.get("Index Name")
        rel = plan.get("Relation Name")
        if idx:
            nodes.append(f"{ntype} ({idx})")
        elif rel:
            nodes.append(f"{ntype} ({rel})")
        else:
            nodes.append(ntype)
    for child in plan.get("Plans", []):
        nodes.extend(_extract_scan_nodes(child))
    return nodes


def _measure_queries(cfg: DatabaseSettings, iterations: int = 5) -> list[dict[str, Any]]:
    queries = _parse_analytics_benchmarks()
    with connect_as("admin", cfg, autocommit=True) as vconn, vconn.cursor() as vcur:
        for tbl in ANALYTICS_TABLES:
            vcur.execute(f"VACUUM ANALYZE analytics.{tbl}")

    results: list[dict[str, Any]] = []
    with connect_as("bi_ro", cfg) as conn, conn.cursor() as cur:
        for title, sql_body in queries:
            exec_times: list[float] = []
            plan_times: list[float] = []
            scan_nodes: list[str] = []
            shared_hit = 0
            shared_read = 0
            for _ in range(iterations):
                cur.execute(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {sql_body}")
                pjson = cur.fetchone()[0][0]
                exec_times.append(float(pjson["Execution Time"]))
                plan_times.append(float(pjson["Planning Time"]))
                top = pjson["Plan"]
                scan_nodes = _extract_scan_nodes(top)
                shared_hit = int(top.get("Shared Hit Blocks", 0))
                shared_read = int(top.get("Shared Read Blocks", 0))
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


def run_analytics_index_benchmark(
    settings: DatabaseSettings | None = None,
    iterations: int = 5,
) -> dict[str, Any]:
    """Benchmark star-schema BI queries BEFORE and AFTER justified analytics index creation."""
    cfg = settings or load_db_settings()

    with connect_as("admin", cfg) as conn, conn.cursor() as cur:
        for idx_name in CUSTOM_ANALYTICS_INDEXES:
            cur.execute(f"DROP INDEX IF EXISTS {idx_name}")
        conn.commit()

    before = _measure_queries(cfg, iterations=iterations)

    with connect_as("admin", cfg) as conn, conn.cursor() as cur:
        cur.execute((PHASE3_DDL_DIR / "03_create_analytics_indexes.sql").read_text(encoding="utf-8"))
        conn.commit()

    after = _measure_queries(cfg, iterations=iterations)

    with connect_as("admin", cfg) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT
                schemaname || '.' || relname AS table_name,
                pg_relation_size(relid) AS heap_bytes,
                pg_indexes_size(relid) AS indexes_bytes,
                pg_total_relation_size(relid) AS total_bytes
            FROM pg_stat_user_tables
            WHERE schemaname = 'analytics'
            ORDER BY relname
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
            WHERE schemaname = 'analytics'
            ORDER BY relname, indexrelname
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
