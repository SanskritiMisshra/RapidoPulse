# RapidoPulse — Phase 3 Star Schema Performance & Access Control Report

**Benchmark Script**: [`src/rapidopulse/warehouse/benchmark.py`](../../src/rapidopulse/warehouse/benchmark.py), [`database/validation/phase_3/03_analytics_benchmark_queries.sql`](../../database/validation/phase_3/03_analytics_benchmark_queries.sql)  
**Machine-Readable Results**: [`artifacts/analytics_query_benchmarks.csv`](artifacts/analytics_query_benchmarks.csv), [`artifacts/analytics_table_sizes.csv`](artifacts/analytics_table_sizes.csv), [`artifacts/analytics_index_sizes.csv`](artifacts/analytics_index_sizes.csv), [`artifacts/bi_ro_rbac_checks.csv`](artifacts/bi_ro_rbac_checks.csv)

---

## 1. Star Schema Load Timings & Idempotency

| Stage | Run Type | Rows Read | Inserted | Updated | Duration |
|---|---|---:|---:|---:|---:|
| Load 6 Dimensions (`dim_*`) | Initial | — | 14,877 total dim rows | 0 | **667.11 ms** (0.67 s) |
| Load `analytics.fact_rides` | Initial | 50,000 | 50,000 | 0 | **7,125.98 ms** (7.13 s) |
| Full Star Schema Reload | Idempotent Restart | 50,000 | **0** | **0** | **2,361.50 ms** (2.36 s) |

---

## 2. Pre-Index vs Post-Index BI Query Benchmarks (`EXPLAIN (ANALYZE, BUFFERS)`)

All 6 representative BI queries were executed **as `rapidopulse_bi_ro`** over **5 warm iterations** after `VACUUM ANALYZE`, comparing primary-key-only execution against our targeted star-schema indexes (`database/ddl/phase_3/03_create_analytics_indexes.sql`):

| BI Query | Before Median (ms) | After Median (ms) | Speedup | Latency Reduction | Shared Hits (Before -> After) | Post-Index Execution Plan |
|---|---:|---:|---:|---:|---:|---|
| **AQ1**: Complete-month (July 2024) completed gross value by service | `52.398` | `31.621` | **1.66×** | `-39.7%` | `1,495 -> 236` (`-84.2%` I/O) | **`Index Only Scan`** (`idx_fact_rides_date_status`) |
| **AQ2**: Single service-category KPI slice (`Bike`, completed) | `41.218` | `16.369` | **2.52×** | **`-60.3%`** | `1,493 -> 88` (`-94.1%` I/O) | **`Index Only Scan`** (`idx_fact_rides_service_status`) |
| **AQ3**: Completed payment rail (`Paytm`) | `31.311` | `6.133` | **5.11×** | **`-80.4%`** | `1,492 -> 47` (`-96.8%` I/O) | **`Index Only Scan`** (`idx_fact_rides_payment_completed`) |
| **AQ4**: Derived base pickup locality (`Kothanur`) | `20.299` | `0.701` | **28.96×** | **`-96.5%`** | `1,746 -> 270` (`-84.5%` I/O) | **`Index Only Scan`** (`idx_fact_rides_pickup_loc`) + `Index Scan` (`idx_dim_location_base_locality`) |
| **AQ5**: Operational speed-anomaly slice (`Bike`, implausible) | `23.507` | `3.012` | **7.80×** | **`-87.2%`** | `1,492 -> 16` (`-98.9%` I/O) | **`Index Only Scan`** (`idx_fact_rides_speed_anomaly`) |
| **AQ6**: Full-table hourly distribution (`vw_hourly_ride_distribution`) | `100.725` | `100.419` | `1.00×` | `-0.3%` | `1,808 -> 1,644` | Full-table baseline *(expected)* |

### Key Architectural Performance Win
Because wide text columns (`source_raw`, `destination_raw`, `payment_method_raw`, `ride_time_raw`) were normalized into integer-keyed dimension tables, `analytics.fact_rides` has a heap size of only **`11.65 MB`** (`12,214,272` B) — **`48.2%` smaller** than `staging.rides_cleaned` (`22.48 MB`). Coupled with covering (`INCLUDE`) and partial indexes + `VACUUM ANALYZE`, **all five filtered BI queries achieved `Index Only Scan`** with **`84.2%–98.9%` buffer I/O reduction**.

---

## 3. Storage Footprint (`analytics` Schema)

| Table | Heap Size | Indexes Size | Total Size |
|---|---:|---:|---:|
| `analytics.fact_rides` (`50,000` rows) | 11.65 MB | 13.22 MB | 24.90 MB |
| `analytics.dim_location` (`13,364` rows) | 1.99 MB | 1.72 MB | 3.74 MB |
| `analytics.dim_time` (`1,440` rows) | 112 KB | 144 KB | 288 KB |
| `analytics.dim_date`, `dim_service`, `dim_ride_status`, `dim_payment_method` | 40 KB total | 160 KB total | 328 KB total |

---

## 4. `rapidopulse_bi_ro` Least-Privilege Access Control Audit (`24/24` PASS)

All 24 live connection probes executed as **`rapidopulse_bi_ro`** passed with `0` failures (`artifacts/bi_ro_rbac_checks.csv`):
- **`17/17` Allowed Reads**: `SELECT COUNT(*)` succeeded across all **7** `analytics` star-schema tables (`dim_*`, `fact_rides`) and all **10** `analytics.vw_*` views.
- **`4/4` Denied Writes**: `INSERT`, `UPDATE`, `DELETE`, and `CREATE TABLE` inside `analytics` raised `InsufficientPrivilege`.
- **`3/3` Denied Cross-Schema Reads**: `SELECT` on `raw.rides_source`, `staging.rides_cleaned`, and `audit.etl_runs` raised `InsufficientPrivilege`.
