# RapidoPulse — Phase 2 Performance & Indexing Benchmark Report

**Environment**: PostgreSQL `17.12` (`x86_64-windows`, `shared_buffers = 256MB`, `work_mem = 16MB`)  
**Benchmark Script**: [`src/rapidopulse/db/benchmark.py`](../../src/rapidopulse/db/benchmark.py), [`database/validation/03_benchmark_queries.sql`](../../database/validation/03_benchmark_queries.sql)  
**Machine-Readable Results**: [`artifacts/query_index_benchmarks.csv`](artifacts/query_index_benchmarks.csv), [`artifacts/table_storage_sizes.csv`](artifacts/table_storage_sizes.csv), [`artifacts/index_storage_sizes.csv`](artifacts/index_storage_sizes.csv)

---

## 1. ETL Ingestion & Transformation Timings

| Pipeline Stage | Run Type | Rows Read | Rows Inserted | Rows Updated | Rows Rejected | Measured Duration | Throughput |
|---|---|---:|---:|---:|---:|---:|---:|
| Raw CSV `COPY` -> `raw.rides_source` | Initial Load | 50,000 | 50,000 | 0 | 0 | **2,735.4 ms** (2.74 s) | ~18,279 rows/sec |
| Set-Based SQL -> `staging.rides_cleaned` | Initial Load | 50,000 | 50,000 | 0 | 0 | **11,444.2 ms** (11.44 s) | ~4,369 rows/sec |
| Raw CSV `COPY` -> `raw.rides_source` | Idempotent Restart | 50,000 | **0** | **0** | 0 | **1,195.7 ms** (1.20 s) | ~41,816 rows/sec |
| Set-Based SQL -> `staging.rides_cleaned` | Idempotent Restart | 50,000 | **0** | **0** | 0 | **8,323.3 ms** (8.32 s) | ~6,007 rows/sec |

- Full cold end-to-end load (`raw` + `staging`) completes in **`14.18` seconds** for `50,000` records including SHA-256 verification, row-level malformed-record checks, regex locality parsing, exact `BIGINT` paise arithmetic, and 12 quality flags.

---

## 2. Pre-Index vs Post-Index Query Benchmarks (`EXPLAIN (ANALYZE, BUFFERS)`)

Each of the 6 representative analytical queries was measured over **5 warm iterations** after `VACUUM ANALYZE staging.rides_cleaned` — first with **only the primary key index** (`rides_cleaned_pkey`), and then with our **5 targeted staging indexes** (`database/ddl/05_create_indexes.sql`).

| Query | Before Median (ms) | After Median (ms) | Speedup | Latency Reduction | Shared Hits (Before -> After) | Execution Plan Transition |
|---|---:|---:|---:|---:|---:|---|
| **Q1**: Date-range completed KPI summary (July 2024, ~45.8% of table) | `41.696` | `36.230` | **1.15×** | `-13.1%` | `2,878 -> 2,902` | `Seq Scan` -> `Bitmap Index Scan (idx_staging_rides_date_status)` |
| **Q2**: Service rollup (`bike`, completed — covering `INCLUDE` index) | `34.338` | `8.361` | **4.11×** | **`-75.7%`** | `2,878 -> 101` (`-96.5%` I/O) | `Seq Scan` -> **`Index Only Scan`** (`idx_staging_rides_service_status`) |
| **Q3**: Derived base locality corridor (`Kothanur -> Gottigere`, 13 rows) | `26.287` | `0.135` | **194.72×** | **`-99.5%`** | `2,878 -> 16` (`-99.4%` I/O) | `Seq Scan` -> `Bitmap Index Scan (idx_staging_rides_base_localities)` |
| **Q4**: Completed payment rail (`Paytm` — partial covering index) | `39.860` | `5.060` | **7.88×** | **`-87.3%`** | `2,878 -> 46` (`-98.4%` I/O) | `Seq Scan` -> **`Index Only Scan`** (`idx_staging_rides_payment_completed`) |
| **Q5**: Speed anomaly monitoring (`bike` + `is_speed_implausible` partial) | `37.295` | `2.129` | **17.52×** | **`-94.3%`** | `2,878 -> 14` (`-99.5%` I/O) | `Seq Scan` -> **`Index Only Scan`** (`idx_staging_rides_speed_anomaly`) |
| **Q6**: Full-table monthly × service-line summary (100% rows baseline) | `74.015` | `71.367` | `1.04×` | `-3.6%` | `2,878 -> 2,878` | `Seq Scan` -> `Seq Scan` *(expected)* |

---

## 3. Operational Tuning Insight: `VACUUM ANALYZE` & Visibility Map

During initial testing **prior** to running `VACUUM ANALYZE`, PostgreSQL's planner fell back to `Seq Scan` on `Q2` (`32.18 ms`) even though `idx_staging_rides_service_status` included all projected columns (`INCLUDE (total_fare_paise, distance_km, duration_min)`). This occurred because freshly bulk-inserted heap pages did not yet have their **visibility map `all-visible` bits** set, disqualifying `Index Only Scan`. Running `VACUUM ANALYZE staging.rides_cleaned` immediately after bulk ETL unlocked `Index Only Scan` across **Q2 (`4.11×`)**, **Q4 (`7.88×`)**, and **Q5 (`17.52×`)**, slashing buffer reads by **`96.5%–99.5%`**.

---

## 4. Index Justification & Storage Footprint Audit

Total non-PK staging index overhead is only **`6.39 MB`** against a `22.48 MB` heap (`28.4%` ratio), avoiding indiscriminate indexing on low-selectivity standalone booleans or unused raw text columns:

| Index Name | Size | Justification & Selectivity |
|---|---:|---|
| `staging.rides_cleaned_pkey` (`ride_id`) | 2,488 KB | Mandatory unique PK & FK lookup key |
| `staging.idx_staging_rides_date_status` (`ride_date, ride_status`) | 376 KB | Date-window slicing (narrow date filters gain even larger speedups than full-month Q1) |
| `staging.idx_staging_rides_service_status` (`services, ride_status INCLUDE ...`) | 3,040 KB | Enables `Index Only Scan` (`4.11×` faster, `-96.5%` I/O) for service-tier KPIs |
| `staging.idx_staging_rides_base_localities` (`source_base_locality, destination_base_locality`) | 1,280 KB | Enables `194.72×` faster corridor lookups (`26.29 ms -> 0.14 ms`) |
| `staging.idx_staging_rides_payment_completed` (`payment_method_clean INCLUDE ... WHERE is_completed`) | 1,496 KB | Partial covering index (`7.88×` faster, `-98.4%` I/O); excludes cancelled rows |
| `staging.idx_staging_rides_speed_anomaly` (`services, implied_speed_kmh WHERE is_speed_implausible`) | 352 KB | Compact partial index (`17.52×` faster, `-99.5%` I/O) covering only the `19.71%` flagged subset |
| `audit.idx_audit_etl_runs_started_at` (`started_at DESC`) | 16 KB | Fast latest-run lookup in `audit.etl_runs` |
