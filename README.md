<div align="center">

# RapidoPulse — Mobility Intelligence & Operations Analytics Platform

**End-to-End Ride-Hailing Analytics & BI Platform · Python · Excel · PostgreSQL 17 · Kimball Star Schema · Power BI (PBIP / TMDL / PBIR) · DAX · SciPy**

[![Phases Completed](https://img.shields.io/badge/Phases-0%20%E2%86%92%204%20Complete-FACC15?style=for-the-badge&logoColor=111827)](reports/phase_4/PHASE_4_FINAL_GATE.md)
[![Automated Tests](https://img.shields.io/badge/Pytest-45%2F45%20Passing-10B981?style=for-the-badge)](tests/)
[![Financial Reconciliation](https://img.shields.io/badge/Paise%20Variance-0%20Paise-141518?style=for-the-badge)](reports/phase_4/PHASE_4_POSTGRES_DAX_RECONCILIATION.md)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17.12-336791?style=for-the-badge&logo=postgresql&logoColor=white)](database/)
[![Power BI](https://img.shields.io/badge/Power%20BI-PBIP%20%7C%20TMDL%20%7C%20PBIR-F2C811?style=for-the-badge&logo=powerbi&logoColor=111827)](powerbi/RapidoPulse.pbip)

<br/>

<a href="reports/phase_4/screenshots/01_executive_overview.png">
  <img src="reports/phase_4/screenshots/01_executive_overview.png" alt="RapidoPulse Executive Overview Dashboard" width="96%"/>
</a>

<sub><em>Flagship Executive Overview — Live-reconciled against PostgreSQL <code>analytics</code> star schema under least-privilege role <code>rapidopulse_bi_ro</code> (click any visual below to view full resolution).</em></sub>

</div>

---

## Executive Snapshot (Exact Integer-Paise Reconciled)

| Metric | Verified Value | Governance / Calculation Scope |
|---|---:|---|
| **Total Bookings** | **`50,000`** | `61` continuous calendar days (`2024-06-17` → `2024-08-16`) |
| **Completed / Cancelled** | **`44,964` (`89.93%`) / `5,036` (`10.07%`)** | Zero records dropped; all anomalies retained via `12` quality flags |
| **Gross Completed Booking Value** | **`INR 24,612,983.05`** | Exact `2,461,298,305` paise (`0` paise variance across Python → PostgreSQL → DAX) |
| **Fare Components** | **Base `INR 23,490,488.78` (`95.44%`) · Misc `INR 1,122,494.27` (`4.56%`)** | Cancelled recorded fare verified **`INR 0.00`** |
| **Service Line Split** | **Passenger `42,541` (`85.08%`) · Parcel `7,459` (`14.92%`)** | Passenger `INR 20.93M` (`85.02%`) · Parcel `INR 3.69M` (`14.98%`) |
| **Avg Completed Fare / Dist / Dur** | **`INR 547.39` · `25.50 km` · `64.37 min`** | Denominators strictly exclude cancelled bookings |

> **Provenance & Governance Disclosure**: Forensic auditing verified that the primary Kaggle dataset (`vishaldeoprasad/bangalore-rapido-ride-services-dataset`, MIT License, `50,000` rows × `13` columns) is a **synthetic Bangalore Rapido-themed dataset**, NOT official Rapido production telemetry. Monetary totals represent **Gross Completed Booking Value (Assumed INR)** — never Rapido platform earnings, commission, or profit. Zero GPS coordinates, driver/customer IDs, or absent Cash/Card rails were fabricated.

---

## Power BI Dashboard Gallery — All 6 Report Pages (`Phase 4`)

Engineered as a version-controlled Power BI Project ([`powerbi/RapidoPulse.pbip`](powerbi/RapidoPulse.pbip)) with **TMDL v4.0** (`8` tables, `41` documented DAX measures, `7` single-direction relationships including `USERELATIONSHIP` for drop localities) and **PBIR v4.0** (`6` visible report pages + Locality Drillthrough + KPI Definitions Tooltip = `119` visuals, `0` overlaps, `0` map visuals, `24/24` zero-paise reconciliation).

<table>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="reports/phase_4/screenshots/01_executive_overview.png">
        <img src="reports/phase_4/screenshots/01_executive_overview.png" alt="Page 1 — Executive Overview" width="100%"/>
      </a>
      <br/>
      <strong>1. Executive Overview</strong><br/>
      <sub>7 KPI cards · Passenger vs Parcel donut &amp; gross split · Service-category distribution · 61-day Total vs Completed trend</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <a href="reports/phase_4/screenshots/02_revenue_fare_analysis.png">
        <img src="reports/phase_4/screenshots/02_revenue_fare_analysis.png" alt="Page 2 — Revenue & Fare Analysis" width="100%"/>
      </a>
      <br/>
      <strong>2. Revenue &amp; Fare Analysis</strong><br/>
      <sub>6 KPI cards · Base (95.44%) + Misc (4.56%) service reconciliation · Fare band distribution · 4-rail digital payment mix (Cash/Card absent)</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="reports/phase_4/screenshots/03_service_performance.png">
        <img src="reports/phase_4/screenshots/03_service_performance.png" alt="Page 3 — Service Performance" width="100%"/>
      </a>
      <br/>
      <strong>3. Service Performance</strong><br/>
      <sub>5 KPI cards · Completion &amp; Cancellation rates by service (chi2 p = 0.306) · Full 12-column Passenger vs Parcel scorecard</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <a href="reports/phase_4/screenshots/04_locality_intelligence.png">
        <img src="reports/phase_4/screenshots/04_locality_intelligence.png" alt="Page 4 — Locality Intelligence" width="100%"/>
      </a>
      <br/>
      <strong>4. Locality Intelligence (Zero GPS / No Map)</strong><br/>
      <sub>Active pickup vs <code>USERELATIONSHIP</code> drop volume · Top-7 duplicate-generator localities (~2x artifact) · Bottom localities · Drillthrough enabled</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="reports/phase_4/screenshots/05_temporal_analysis.png">
        <img src="reports/phase_4/screenshots/05_temporal_analysis.png" alt="Page 5 — Temporal Analysis" width="100%"/>
      </a>
      <br/>
      <strong>5. Temporal Analysis</strong><br/>
      <sub>61-day daily volume · Flat 24-hour distribution (p = 0.455) · Normalized 9-WD vs 8-WE daily rates · Explicit Partial (Jun/Aug) vs Complete (Jul) month table</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <a href="reports/phase_4/screenshots/06_data_quality_monitoring.png">
        <img src="reports/phase_4/screenshots/06_data_quality_monitoring.png" alt="Page 6 — Data Quality & Anomaly Monitoring" width="100%"/>
      </a>
      <br/>
      <strong>6. Data Quality &amp; Anomaly Monitoring</strong><br/>
      <sub>6 anomaly KPIs · Speed anomalies by service · Synthetic data limitations summary · Complete 12-flag non-destructive monitor (<code>DQF-01</code>–<code>DQF-12</code>)</sub>
    </td>
  </tr>
</table>

---

## Business EDA & Statistical Analysis Visuals (`Phase 1`)

Generated deterministically by [`src/rapidopulse/eda/charts.py`](src/rapidopulse/eda/charts.py) alongside `14` SciPy statistical hypothesis tests, an executed Jupyter notebook ([`notebooks/01_business_eda.ipynb`](notebooks/01_business_eda.ipynb)), and a `9`-sheet dynamic Excel workbook ([`excel/RapidoPulse_Business_Analytics.xlsx`](excel/RapidoPulse_Business_Analytics.xlsx)).

<table>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="reports/phase_1/charts/01_service_volume_and_gross_fare.png">
        <img src="reports/phase_1/charts/01_service_volume_and_gross_fare.png" alt="Service Volume and Gross Fare" width="100%"/>
      </a>
      <br/>
      <strong>Service Volume &amp; Gross Completed Fare</strong><br/>
      <sub>Booking volume and exact gross booking value segmented across all 5 service tiers</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <a href="reports/phase_1/charts/02_fare_distribution_and_components.png">
        <img src="reports/phase_1/charts/02_fare_distribution_and_components.png" alt="Fare Distribution and Components" width="100%"/>
      </a>
      <br/>
      <strong>Fare Distribution &amp; Charge Components</strong><br/>
      <sub>Uniform U(50,1000) base fare + U(0,50) miscellaneous charge decomposition</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="reports/phase_1/charts/03_temporal_monthly_and_dow_normalization.png">
        <img src="reports/phase_1/charts/03_temporal_monthly_and_dow_normalization.png" alt="Temporal Monthly and DOW Normalization" width="100%"/>
      </a>
      <br/>
      <strong>Monthly &amp; Day-of-Week Normalization</strong><br/>
      <sub>Corrects partial June/August boundary distortion and 9-weekday vs 8-weekend count skew</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <a href="reports/phase_1/charts/04_service_hourly_heatmap.png">
        <img src="reports/phase_1/charts/04_service_hourly_heatmap.png" alt="Service Hourly Heatmap" width="100%"/>
      </a>
      <br/>
      <strong>Service × Hour Demand Heatmap</strong><br/>
      <sub>Confirms flat 24-hour synthetic demand across all services (no rush-hour peak)</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="reports/phase_1/charts/05_top_derived_base_localities.png">
        <img src="reports/phase_1/charts/05_top_derived_base_localities.png" alt="Top Derived Base Localities" width="100%"/>
      </a>
      <br/>
      <strong>Top Derived Base Localities</strong><br/>
      <sub>Highlights the ~2x synthetic generator duplication spike across the top 7 Bangalore areas</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <a href="reports/phase_1/charts/06_operational_speed_and_payment_mix.png">
        <img src="reports/phase_1/charts/06_operational_speed_and_payment_mix.png" alt="Operational Speed and Payment Mix" width="100%"/>
      </a>
      <br/>
      <strong>Operational Implied Speed &amp; Payment Mix</strong><br/>
      <sub>Exposes 19.71% implausible speeds and uniform 4-rail digital payment distribution</sub>
    </td>
  </tr>
</table>

---

## Forensic Dataset Discovery & Audit Visuals (`Phase 0`)

Generated by [`src/rapidopulse/reporting/charts.py`](src/rapidopulse/reporting/charts.py) during independent Phase 0 feasibility auditing prior to any downstream modeling.

<table>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="reports/phase_0/charts/01_service_mix_and_fare_parity.png">
        <img src="reports/phase_0/charts/01_service_mix_and_fare_parity.png" alt="Service Mix and Fare Parity Audit" width="100%"/>
      </a>
      <br/>
      <strong>Service Mix &amp; Cross-Tier Fare Parity</strong><br/>
      <sub>Demonstrates identical ~INR 547 mean fare across Bike, Auto, Cab Economy, Parcel &amp; Bike Lite (Kruskal p = 0.906)</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <a href="reports/phase_0/charts/02_temporal_uniformity_audit.png">
        <img src="reports/phase_0/charts/02_temporal_uniformity_audit.png" alt="Temporal Uniformity Audit" width="100%"/>
      </a>
      <br/>
      <strong>Temporal Uniformity Forensic Audit</strong><br/>
      <sub>61-day daily (chi2 p = 0.866) and 24-hour hourly (chi2 p = 0.455) synthetic uniformity proof</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="reports/phase_0/charts/03_financial_fare_vs_distance.png">
        <img src="reports/phase_0/charts/03_financial_fare_vs_distance.png" alt="Financial Fare vs Distance Decoupling" width="100%"/>
      </a>
      <br/>
      <strong>Fare vs. Distance Decoupling Audit</strong><br/>
      <sub>Verifies zero economic correlation between fare and ride distance (Pearson r = -0.0047)</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <a href="reports/phase_0/charts/04_kinematic_speed_plausibility.png">
        <img src="reports/phase_0/charts/04_kinematic_speed_plausibility.png" alt="Kinematic Speed Plausibility Audit" width="100%"/>
      </a>
      <br/>
      <strong>Kinematic Speed Plausibility Audit</strong><br/>
      <sub>Flags 7,559 rides &gt;60 km/h (3,293 &gt;100 km/h, max 299.8 km/h) and 2,296 rides &lt;3 km/h</sub>
    </td>
  </tr>
</table>

---

## End-to-End Platform Architecture (`Phases 0 → 4`)

```mermaid
flowchart LR
    A["Immutable Raw CSV<br/>(50,000 rows · SHA-256 Verified)"] --> B["Phase 0 & 1: Python Audit + EDA<br/>SciPy (14 tests) · Excel (9 sheets) · Notebook"]
    A --> C["Phase 2: PostgreSQL 17<br/>raw + staging (BIGINT paise) + audit"]
    C --> D["Phase 3: Kimball Star Schema<br/>analytics.fact_rides + 6 dims + 10 views"]
    D -->|"rapidopulse_bi_ro (RBAC 24/24)"| E["Phase 4: Power BI PBIP<br/>TMDL (41 DAX) + PBIR (6 Pages + Drillthrough + Tooltip)"]
```

### Completed Milestones

- **Phase 0 — Dataset Discovery, Profiling & Feasibility Audit**: Verified Kaggle MIT dataset (`50,000 × 13`), SHA-256 immutability manifest, isolated secondary GitHub comparison, `10` audit reports, `4` diagnostic charts, `18` pytest checks.
- **Phase 1 — Business EDA, Statistical Analysis & Excel Reporting**: Modular `src/rapidopulse/eda/`, exact paise financial reconciliation, `14` SciPy hypothesis tests, `9`-sheet dynamic Excel workbook, executed EDA notebook, `6` charts, `6` reports, `11` pytest checks.
- **Phase 2 — PostgreSQL 17 Database Engineering**: `4` schemas (`raw`, `staging`, `analytics`, `audit`), `3` least-privilege roles (`rapidopulse_admin`, `rapidopulse_etl`, `rapidopulse_bi_ro`), idempotent `COPY` ETL with quarantine, `0`-paise reconciliation, benchmarks, `5` reports, `7` pytest checks.
- **Phase 3 — Dimensional Star Schema Modeling & Analytical SQL**: `6` dimensions + `fact_rides` (`50,000` 1:1 `ride_id` grain, all `12` quality flags preserved), `10` fan-out-safe BI views, `24/24` RBAC verification, `Index Only Scan` speedups (`1.66×`–`28.96×`), ER diagram, `6` reports, `5` pytest checks.
- **Phase 4 — Power BI Dashboard Engineering**: `powerbi/RapidoPulse.pbip` (TMDL v4.0 + PBIR v4.0), Rapido Yellow & Charcoal light-canvas theme, `41` DAX measures, `24/24` zero-paise PostgreSQL reconciliation, `6` high-resolution screenshots, `5` reports, `4` pytest checks.

---

## Reproducing the Full Pipeline (`Phases 0–4`)

```powershell
$env:PYTHONPATH = "D:\RapidoPulse\src"

# Phase 0 — Dataset discovery, profiling & feasibility audit
python -m rapidopulse.cli

# Phase 1 — Business EDA, SciPy hypothesis tests, charts & 9-sheet Excel workbook
python -m rapidopulse.eda.run_phase1

# Phase 2 — PostgreSQL raw/staging ETL, SQL validation & index benchmarks
python -m rapidopulse.db.run_phase2

# Phase 3 — Dimensional star schema, 10 BI views, RBAC checks & benchmarks
python -m rapidopulse.warehouse.run_phase3

# Phase 4 — PBIP/TMDL/PBIR build, 24-point DAX-vs-PostgreSQL reconciliation & 6 screenshots
python -m rapidopulse.powerbi.run_phase4

# Run full automated regression suite across all phases (45 tests)
python -m pytest -v
```

### Opening the Power BI Report (`powerbi/RapidoPulse.pbip`)

1. Start the local PostgreSQL `17.12` `rapidopulse` database (`python -m rapidopulse.db.provision`).
2. Open [`powerbi/RapidoPulse.pbip`](powerbi/RapidoPulse.pbip) in **Power BI Desktop** (March 2024+ with PBIP/TMDL/PBIR support).
3. Authenticate using **Database** credentials with least-privilege role `rapidopulse_bi_ro` (password from your local gitignored `.env`).

---

## Key Documentation Index

| Phase | Core Deliverables |
|---|---|
| **Phase 0** | [Dataset Inventory](reports/phase_0/DATASET_INVENTORY.md) · [Data Quality Report](reports/phase_0/DATA_QUALITY_REPORT.md) · [Business Feasibility](reports/phase_0/BUSINESS_FEASIBILITY_MATRIX.md) · [Secondary Comparison](reports/phase_0/SECONDARY_DATASET_COMPARISON.md) · [Final Gate](reports/phase_0/PHASE_0_FINAL_GATE.md) |
| **Phase 1** | [Findings](reports/phase_1/PHASE_1_FINDINGS.md) · [KPI Dictionary](reports/phase_1/PHASE_1_KPI_DICTIONARY.md) · [Statistical Analysis](reports/phase_1/PHASE_1_STATISTICAL_ANALYSIS.md) · [Recommendations](reports/phase_1/PHASE_1_BUSINESS_RECOMMENDATIONS.md) · [Final Gate](reports/phase_1/PHASE_1_FINAL_GATE.md) |
| **Phase 2** | [Database Design](reports/phase_2/PHASE_2_DATABASE_DESIGN.md) · [Data Dictionary](reports/phase_2/PHASE_2_DATA_DICTIONARY.md) · [Reconciliation](reports/phase_2/PHASE_2_RECONCILIATION.md) · [Performance](reports/phase_2/PHASE_2_PERFORMANCE.md) · [Final Gate](reports/phase_2/PHASE_2_FINAL_GATE.md) |
| **Phase 3** | [Dimensional Model & ER Diagram](reports/phase_3/PHASE_3_DIMENSIONAL_MODEL.md) · [KPI Catalog](reports/phase_3/PHASE_3_KPI_CATALOG.md) · [Reconciliation](reports/phase_3/PHASE_3_RECONCILIATION.md) · [Performance](reports/phase_3/PHASE_3_PERFORMANCE.md) · [Final Gate](reports/phase_3/PHASE_3_FINAL_GATE.md) |
| **Phase 4** | [DAX Measure Dictionary](reports/phase_4/PHASE_4_DAX_MEASURE_DICTIONARY.md) · [Dashboard Design](reports/phase_4/PHASE_4_DASHBOARD_DESIGN.md) · [PostgreSQL-to-DAX Reconciliation](reports/phase_4/PHASE_4_POSTGRES_DAX_RECONCILIATION.md) · [Power Query Docs](reports/phase_4/PHASE_4_POWER_QUERY_DOCUMENTATION.md) · [Final Gate](reports/phase_4/PHASE_4_FINAL_GATE.md) |

---

## Project Structure

```text
RapidoPulse/
├── data/                       # Gitignored immutable local raw/interim/processed datasets
├── database/                   # PostgreSQL DDL, least-privilege roles, ETL, validation & BI views
├── excel/                      # Phase 1 9-sheet executive Excel workbook
├── notebooks/                  # Executed Phase 1 business EDA notebook
├── powerbi/                    # Phase 4 Power BI Project (RapidoPulse.pbip + TMDL + PBIR)
├── src/rapidopulse/            # Modular Python packages (profiling, validation, eda, db, warehouse, powerbi)
├── reports/phase_0..phase_4/   # 32 analytical reports, 16 charts/screenshots & machine-readable CSV/JSON artifacts
├── tests/phase_0..phase_4/     # 45 automated pytest tests across all phases
├── requirements.txt
├── pyproject.toml
└── .gitignore
```

## Attribution

Primary dataset: Vishal Deo Prasad, *Bangalore Rapido Ride Services Dataset* (v1, 2024-08-16), Kaggle, licensed under the **MIT License**.
