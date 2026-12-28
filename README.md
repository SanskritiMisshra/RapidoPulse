# RapidoPulse — Mobility Intelligence & Operations Analytics Platform

**Current Stage**: Phase 4 — Power BI Dashboard Engineering (**Complete — Awaiting Review Before Deployment**)

## Overview

RapidoPulse is an end-to-end ride-hailing analytics and business intelligence platform engineered across Python, Excel, PostgreSQL, SQL, Power BI (PBIP/TMDL/PBIR), DAX, and statistical analysis.

- **Phase 0 (Approved)**: Acquired, verified, profiled, and audited the primary Kaggle dataset (`vishaldeoprasad/bangalore-rapido-ride-services-dataset`, MIT License) and compared it in isolation against a secondary GitHub reference workbook.
- **Phase 1 (Approved)**: Built modular business EDA (`src/rapidopulse/eda/`), exact integer-paise financial reconciliation, `14` SciPy statistical hypothesis tests, a `9`-sheet dynamic Excel workbook (`excel/RapidoPulse_Business_Analytics.xlsx`), an executed EDA notebook (`notebooks/01_business_eda.ipynb`), `6` diagnostic charts, `21` CSV/JSON artifacts, and `6` Phase 1 reports.
- **Phase 2 (Approved)**: Engineered PostgreSQL `17.12` database (`rapidopulse`) with `4` schemas (`raw`, `staging`, `analytics`, `audit`), `3` least-privilege roles (`rapidopulse_admin`, `rapidopulse_etl`, `rapidopulse_bi_ro`), idempotent `COPY`-based ETL with malformed-row quarantine, exact `BIGINT` paise / `NUMERIC(10,2)` staging table, independent SQL reconciliation (`0` paise diff), and pre/post-index benchmarks.
- **Phase 3 (Approved)**: Modeled Kimball star schema in `analytics` (`6` dimensions + `fact_rides`, exact 1:1 `ride_id` grain across `50,000` rows, all `12` quality flags preserved), `10` fan-out-safe BI views, `10/10` exact-paise financial controls (`0` paise diff), `24/24` `rapidopulse_bi_ro` RBAC checks, and `Index Only Scan` benchmarks (`1.66×`–`28.96×` speedups).
- **Phase 4 (Complete)**: Built a `6`-page interactive Rapido Yellow & Charcoal light-canvas Power BI Project (`powerbi/RapidoPulse.pbip`, TMDL v4.0 Semantic Model + PBIR v4.0 Report) + Locality Drillthrough & KPI Tooltip support pages (`8` pages, `119` visuals, `41` documented DAX measures, `7` single-direction relationships with `USERELATIONSHIP` for drop localities), connected to PostgreSQL `analytics` as `rapidopulse_bi_ro`, achieving **`24/24` PASS (`0` paise variance)** reconciliation and `6` verified `1600 × 900` dashboard screenshots.

> **Provenance & Governance Disclosure**: Forensic auditing verified that the primary dataset (`50,000` rows × `13` columns, `2024-06-17` to `2024-08-16`) is a **synthetic Bangalore Rapido-themed dataset**, NOT official Rapido production telemetry. Gross completed fares (`INR 24,612,983.05` assumed) represent **Gross Completed Booking Value**, not Rapido net revenue.

## Reproducing Phases 0–4

```powershell
$env:PYTHONPATH = "D:\RapidoPulse\src"

# Phase 0 audit
python -m rapidopulse.cli

# Phase 1 EDA, SciPy stats, charts, and Excel workbook
python -m rapidopulse.eda.run_phase1

# Phase 2 PostgreSQL raw/staging ETL, SQL validation & benchmarks
python -m rapidopulse.db.run_phase2

# Phase 3 analytics star schema, BI views, reconciliation & benchmarks
python -m rapidopulse.warehouse.run_phase3

# Phase 4 PBIP/TMDL/PBIR build, 24-point DAX-vs-PostgreSQL reconciliation & screenshots
python -m rapidopulse.powerbi.run_phase4

# Run full automated test suite (Phases 0–4: 45 tests)
python -m pytest
```

## Opening the Power BI Dashboard (`powerbi/RapidoPulse.pbip`)

1. Ensure the local PostgreSQL `17.12` `rapidopulse` database is running.
2. Open `powerbi/RapidoPulse.pbip` in **Power BI Desktop** (March 2024 or later with PBIP/TMDL/PBIR preview features enabled if required).
3. Authenticate using **Database** credentials with least-privilege user `rapidopulse_bi_ro` (password from local gitignored `.env`). No credentials are stored in the repository.

## Project Structure

```text
RapidoPulse/
├── data/                       # Gitignored immutable local raw/interim/processed data
├── database/                   # PostgreSQL DDL, roles, ETL, validation & Phase 3 views
├── excel/                      # Phase 1 9-sheet executive Excel workbook
├── notebooks/                  # Executed Phase 1 business EDA notebook
├── powerbi/                    # Phase 4 Power BI Project (PBIP + TMDL + PBIR)
│   ├── RapidoPulse.pbip
│   ├── RapidoPulse.SemanticModel/
│   └── RapidoPulse.Report/
├── src/rapidopulse/
│   ├── profiling/              # Phase 0 dataset profiling
│   ├── validation/             # Phase 0 quality & integrity checks
│   ├── reporting/              # Phase 0 exporters & charts
│   ├── eda/                    # Phase 1 EDA, SciPy stats & Excel builder
│   ├── db/                     # Phase 2 PostgreSQL provisioning, ETL & validation
│   ├── warehouse/              # Phase 3 dimensional star schema & views runner
│   └── powerbi/                # Phase 4 PBIR builder, DAX/PG validator & screenshot renderer
├── reports/
│   ├── phase_0/                # 10 Phase 0 audit reports, artifacts/ & charts/
│   ├── phase_1/                # 6 Phase 1 EDA/statistical reports, artifacts/ & charts/
│   ├── phase_2/                # 5 Phase 2 database engineering reports & artifacts/
│   ├── phase_3/                # 6 Phase 3 dimensional model reports, ER diagram & artifacts/
│   └── phase_4/                # 5 Phase 4 Power BI reports, 6 screenshots & artifacts/
├── tests/                      # Automated pytest suites for Phases 0, 1, 2, 3, and 4
├── requirements.txt
├── pyproject.toml
└── .gitignore
```

## Phase 4 Deliverables (`reports/phase_4/`)

1. [`PHASE_4_DAX_MEASURE_DICTIONARY.md`](reports/phase_4/PHASE_4_DAX_MEASURE_DICTIONARY.md)
2. [`PHASE_4_DASHBOARD_DESIGN.md`](reports/phase_4/PHASE_4_DASHBOARD_DESIGN.md)
3. [`PHASE_4_POSTGRES_DAX_RECONCILIATION.md`](reports/phase_4/PHASE_4_POSTGRES_DAX_RECONCILIATION.md)
4. [`PHASE_4_POWER_QUERY_DOCUMENTATION.md`](reports/phase_4/PHASE_4_POWER_QUERY_DOCUMENTATION.md)
5. [`PHASE_4_FINAL_GATE.md`](reports/phase_4/PHASE_4_FINAL_GATE.md)

## Attribution

Primary dataset: Vishal Deo Prasad, *Bangalore Rapido Ride Services Dataset* (v1, 2024-08-16), Kaggle, licensed under the **MIT License**.
