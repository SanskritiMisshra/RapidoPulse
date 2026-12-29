<div align="center">

# RapidoPulse — Mobility Intelligence & Operations Analytics Platform

**End-to-End Ride-Hailing Analytics & BI Platform · Python · Excel · PostgreSQL 17 · Kimball Star Schema · Native Power BI Desktop (`2.161.851.0`) · TMDL · PBIR · DAX · SciPy**

[![Power BI Desktop](https://img.shields.io/badge/Power%20BI%20Desktop-2.161.851.0%20Live-FFD500?style=for-the-badge&logo=powerbi&logoColor=151515)](reports/phase_4/PHASE_4_NATIVE_POWER_BI_VALIDATION.md)
[![Automated Tests](https://img.shields.io/badge/Pytest-45%2F45%20Passing-269B63?style=for-the-badge)](tests/)
[![Financial Reconciliation](https://img.shields.io/badge/VertiPaq%20vs%20PG-0%20Paise%20Variance-151515?style=for-the-badge)](reports/phase_4/PHASE_4_POSTGRES_DAX_RECONCILIATION.md)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17.12-336791?style=for-the-badge&logo=postgresql&logoColor=white)](database/)
[![DAX Measures](https://img.shields.io/badge/DAX-49%20Live%20Measures-FFC400?style=for-the-badge&logoColor=151515)](reports/phase_4/PHASE_4_DAX_MEASURE_DICTIONARY.md)

<br/>

<a href="reports/phase_4/screenshots/native/01_executive_overview_native.png">
  <img src="reports/phase_4/screenshots/native/01_executive_overview_native.png" alt="RapidoPulse Native Power BI Desktop — Executive Overview" width="96%"/>
</a>

<sub><em>Actual Microsoft Power BI Desktop <code>2.161.851.0</code> capture — Live Import refresh from PostgreSQL <code>analytics</code> star schema under least-privilege role <code>rapidopulse_bi_ro</code> (click any visual below to view full resolution).</em></sub>

</div>

---

## Executive Snapshot (Live VertiPaq & PostgreSQL Exact-Paise Reconciled)

| Metric | Live Power BI DAX Result | Governance / Calculation Scope |
|---|---:|---|
| **Total Bookings** | **`50,000`** | `61` continuous calendar days (`2024-06-17` → `2024-08-16`) |
| **Completed / Cancelled** | **`44,964` (`89.93%`) / `5,036` (`10.07%`)** | Zero records dropped; all anomalies retained via `12` quality flags |
| **Gross Completed Booking Value** | **`₹24,612,983.05`** | Exact `2,461,298,305` paise (`0` paise variance: Python → PostgreSQL → Live Power BI VertiPaq) |
| **Fare Components** | **Base `₹23,490,488.78` (`95.44%`) · Misc `₹1,122,494.27` (`4.56%`)** | Cancelled recorded fare verified **`₹0.00`** |
| **Service Line Split** | **Passenger `42,541` (`85.08%`) · Parcel `7,459` (`14.92%`)** | Passenger `₹20.93M` (`85.02%`) · Parcel `₹3.69M` (`14.98%`) |
| **Avg Completed Fare / Dist / Dur** | **`₹547.39` · `25.50 km` · `64.37 min`** | Denominators strictly exclude cancelled bookings |
| **Data Quality Controls** | **`0` Dup IDs · `7,559` `>60 km/h` · `3,293` `>100 km/h` · `2,296` `<3 km/h`** | Exact PostgreSQL decimal arithmetic preserved natively in VertiPaq |

> **Provenance & Governance Disclosure**: RapidoPulse uses a simulated Rapido-style dataset (`vishaldeoprasad/bangalore-rapido-ride-services-dataset`, MIT License, `50,000` rows × `13` columns) for independent analytical and educational purposes. It does not represent actual Rapido operational data. Monetary values represent **Gross Completed Booking Value (Assumed INR)** — never Rapido platform earnings, commission, or profit. Zero GPS coordinates, driver/customer IDs, or absent Cash/Card payment rails were fabricated.

---

## Native Power BI Desktop Dashboard Gallery — All 6 Live Pages (`Phase 4`)

Built as an editable Power BI Project ([`powerbi/RapidoPulse.pbip`](powerbi/RapidoPulse.pbip)) and validated live inside **Microsoft Power BI Desktop `2.161.851.0`**: **`8`** Import-mode VertiPaq tables (`Currency.Type` + exact `int64` paise), **`7`** single-direction relationships (`USERELATIONSHIP` live-verified for Drop Localities), **`49`** live-evaluated DAX measures + `fact_rides[fare_band]` calculated column, **`6`** visible pages + Locality Drillthrough + KPI Definitions Tooltip (**`131`** native Power BI visuals, `0` broken visuals, `0` maps, `0` paise variance).

<table>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="reports/phase_4/screenshots/native/01_executive_overview_native.png">
        <img src="reports/phase_4/screenshots/native/01_executive_overview_native.png" alt="Native Power BI — Page 1 Executive Overview" width="100%"/>
      </a>
      <br/>
      <strong>1. Executive Overview</strong><br/>
      <sub>6 exact-precision KPIs (50,000 rides · ₹24,612,983.05) · Daily Ride Trend · Completed vs Cancelled &amp; Passenger vs Parcel donuts · Service &amp; Payment bars</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <a href="reports/phase_4/screenshots/native/02_revenue_fare_analysis_native.png">
        <img src="reports/phase_4/screenshots/native/02_revenue_fare_analysis_native.png" alt="Native Power BI — Page 2 Revenue & Fare Analysis" width="100%"/>
      </a>
      <br/>
      <strong>2. Revenue &amp; Fare Analysis</strong><br/>
      <sub>4 monetary KPIs (Assumed INR) · Daily Gross Value · Base vs Misc stacked column · Avg Fare by Service · Payment Gross Value · Fare Band Distribution · Line donut</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="reports/phase_4/screenshots/native/03_service_performance_native.png">
        <img src="reports/phase_4/screenshots/native/03_service_performance_native.png" alt="Native Power BI — Page 3 Service Performance" width="100%"/>
      </a>
      <br/>
      <strong>3. Service Performance</strong><br/>
      <sub>Passenger (42,541 / 85.08%) vs Parcel (7,459 / 14.92%) · 7 comparative visuals: Volume, Completion %, Cancellation %, Line split, Avg Fare, Distance &amp; Duration</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <a href="reports/phase_4/screenshots/native/04_locality_intelligence_native.png">
        <img src="reports/phase_4/screenshots/native/04_locality_intelligence_native.png" alt="Native Power BI — Page 4 Locality Intelligence" width="100%"/>
      </a>
      <br/>
      <strong>4. Locality Intelligence (Zero GPS / No Map)</strong><br/>
      <sub>152 base localities · 49,993 routes · Top 10 Pickup vs Top 10 Drop (<code>USERELATIONSHIP</code>) · Separate Pickup/Drop table · 7 Duplicate-Generator Localities table</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="reports/phase_4/screenshots/native/05_temporal_analysis_native.png">
        <img src="reports/phase_4/screenshots/native/05_temporal_analysis_native.png" alt="Native Power BI — Page 5 Temporal Analysis" width="100%"/>
      </a>
      <br/>
      <strong>5. Temporal Analysis</strong><br/>
      <sub>61 active dates · Avg 819.67/day · Normalized Weekday (819.47) vs Weekend (820.25) · Daily, Hourly (00–23), DOW &amp; Explicit Partial/Complete Monthly table</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <a href="reports/phase_4/screenshots/native/06_data_quality_monitoring_native.png">
        <img src="reports/phase_4/screenshots/native/06_data_quality_monitoring_native.png" alt="Native Power BI — Page 6 Data Quality & Anomaly Monitoring" width="100%"/>
      </a>
      <br/>
      <strong>6. Data Quality &amp; Anomaly Monitoring</strong><br/>
      <sub>50,000 rows · 0 dup IDs · 7,559 &gt;60 km/h · 3,293 &gt;100 km/h · 2,296 exact &lt;3 km/h · 5,036 cancelled telemetry · 4 raw self-loops · 340 intra-area · Limitations</sub>
    </td>
  </tr>
</table>

<details>
<summary><strong>View Additional High-DPI Live-PostgreSQL Executive Renders (6 Pages)</strong></summary>
<br/>
<table>
  <tr>
    <td width="50%" align="center"><a href="reports/phase_4/screenshots/01_executive_overview.png"><img src="reports/phase_4/screenshots/01_executive_overview.png" alt="Executive Render 1" width="100%"/></a><br/><sub>Executive Overview (High-DPI Render)</sub></td>
    <td width="50%" align="center"><a href="reports/phase_4/screenshots/02_revenue_fare_analysis.png"><img src="reports/phase_4/screenshots/02_revenue_fare_analysis.png" alt="Executive Render 2" width="100%"/></a><br/><sub>Revenue &amp; Fare Analysis (High-DPI Render)</sub></td>
  </tr>
  <tr>
    <td width="50%" align="center"><a href="reports/phase_4/screenshots/03_service_performance.png"><img src="reports/phase_4/screenshots/03_service_performance.png" alt="Executive Render 3" width="100%"/></a><br/><sub>Service Performance (High-DPI Render)</sub></td>
    <td width="50%" align="center"><a href="reports/phase_4/screenshots/04_locality_intelligence.png"><img src="reports/phase_4/screenshots/04_locality_intelligence.png" alt="Executive Render 4" width="100%"/></a><br/><sub>Locality Intelligence (High-DPI Render)</sub></td>
  </tr>
  <tr>
    <td width="50%" align="center"><a href="reports/phase_4/screenshots/05_temporal_analysis.png"><img src="reports/phase_4/screenshots/05_temporal_analysis.png" alt="Executive Render 5" width="100%"/></a><br/><sub>Temporal Analysis (High-DPI Render)</sub></td>
    <td width="50%" align="center"><a href="reports/phase_4/screenshots/06_data_quality_monitoring.png"><img src="reports/phase_4/screenshots/06_data_quality_monitoring.png" alt="Executive Render 6" width="100%"/></a><br/><sub>Data Quality Monitor — All 12 Flags (High-DPI Render)</sub></td>
  </tr>
</table>
</details>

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
      <sub>Identical ~₹547 mean fare across Bike, Auto, Cab Economy, Parcel &amp; Bike Lite (Kruskal p = 0.906)</sub>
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
      <sub>Flags 7,559 rides &gt;60 km/h (3,293 &gt;100 km/h, max 299.8 km/h) and 2,296 exact rides &lt;3 km/h</sub>
    </td>
  </tr>
</table>

---

## End-to-End Platform Architecture (`Phases 0 → 4`)

```mermaid
flowchart LR
    A["Immutable Raw CSV<br/>(50,000 rows · SHA-256 Verified)"] --> B["Phase 0 & 1: Python Audit + EDA<br/>SciPy (14 tests) · Excel (9 sheets) · Notebook"]
    A --> C["Phase 2: PostgreSQL 17.12<br/>raw + staging (BIGINT paise) + audit"]
    C --> D["Phase 3: Kimball Star Schema<br/>analytics.fact_rides + 6 dims + 10 views"]
    D -->|"rapidopulse_bi_ro · Import Mode"| E["Phase 4: Native Power BI Desktop 2.161<br/>TMDL (49 DAX) + PBIR (6 Pages · 131 Visuals)"]
```

### Completed Milestones

- **Phase 0 — Dataset Discovery, Profiling & Feasibility Audit**: Verified Kaggle MIT dataset (`50,000 × 13`), SHA-256 immutability manifest, isolated secondary GitHub comparison, `10` audit reports, `4` diagnostic charts, `18` pytest checks.
- **Phase 1 — Business EDA, Statistical Analysis & Excel Reporting**: Modular `src/rapidopulse/eda/`, exact paise financial reconciliation, `14` SciPy hypothesis tests, `9`-sheet dynamic Excel workbook, executed EDA notebook, `6` charts, `6` reports, `11` pytest checks.
- **Phase 2 — PostgreSQL 17 Database Engineering**: `4` schemas (`raw`, `staging`, `analytics`, `audit`), `3` least-privilege roles (`rapidopulse_admin`, `rapidopulse_etl`, `rapidopulse_bi_ro`), idempotent `COPY` ETL with quarantine, `0`-paise reconciliation, benchmarks, `5` reports, `7` pytest checks.
- **Phase 3 — Dimensional Star Schema Modeling & Analytical SQL**: `6` dimensions + `fact_rides` (`50,000` 1:1 `ride_id` grain, all `12` quality flags preserved), `10` fan-out-safe BI views, `24/24` RBAC verification, `Index Only Scan` speedups (`1.66×`–`28.96×`), ER diagram, `6` reports, `5` pytest checks.
- **Phase 4 — Native Power BI Dashboard Engineering**: Opened, refreshed, reconciled, and validated [`powerbi/RapidoPulse.pbip`](powerbi/RapidoPulse.pbip) live inside **Microsoft Power BI Desktop `2.161.851.0`** (`8` VertiPaq tables, `7` relationships, `49` live-evaluated DAX measures, `131` native visuals, `0` paise variance verified via ADOMD, `6` native Desktop screenshots, `6` reports, `4` pytest checks).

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

# Phase 4 — PBIP/TMDL/PBIR build, 24-point DAX-vs-PostgreSQL reconciliation & audit artifacts
python -m rapidopulse.powerbi.run_phase4

# Run full automated regression suite across all phases (45 tests)
python -m pytest -v
```

### Opening the Native Power BI Report (`powerbi/RapidoPulse.pbip`)

1. Start the local PostgreSQL `17.12` `rapidopulse` database (`python -m rapidopulse.db.provision`).
2. Open [`powerbi/RapidoPulse.pbip`](powerbi/RapidoPulse.pbip) in **Power BI Desktop** (`2.161.851.0` or newer).
3. Authenticate using **Database** credentials with least-privilege role `rapidopulse_bi_ro` (password from your local gitignored `.env`) and click **Refresh** (Import mode).

---

## Key Documentation Index

| Phase | Core Deliverables |
|---|---|
| **Phase 0** | [Dataset Inventory](reports/phase_0/DATASET_INVENTORY.md) · [Data Quality Report](reports/phase_0/DATA_QUALITY_REPORT.md) · [Business Feasibility](reports/phase_0/BUSINESS_FEASIBILITY_MATRIX.md) · [Secondary Comparison](reports/phase_0/SECONDARY_DATASET_COMPARISON.md) · [Final Gate](reports/phase_0/PHASE_0_FINAL_GATE.md) |
| **Phase 1** | [Findings](reports/phase_1/PHASE_1_FINDINGS.md) · [KPI Dictionary](reports/phase_1/PHASE_1_KPI_DICTIONARY.md) · [Statistical Analysis](reports/phase_1/PHASE_1_STATISTICAL_ANALYSIS.md) · [Recommendations](reports/phase_1/PHASE_1_BUSINESS_RECOMMENDATIONS.md) · [Final Gate](reports/phase_1/PHASE_1_FINAL_GATE.md) |
| **Phase 2** | [Database Design](reports/phase_2/PHASE_2_DATABASE_DESIGN.md) · [Data Dictionary](reports/phase_2/PHASE_2_DATA_DICTIONARY.md) · [Reconciliation](reports/phase_2/PHASE_2_RECONCILIATION.md) · [Performance](reports/phase_2/PHASE_2_PERFORMANCE.md) · [Final Gate](reports/phase_2/PHASE_2_FINAL_GATE.md) |
| **Phase 3** | [Dimensional Model & ER Diagram](reports/phase_3/PHASE_3_DIMENSIONAL_MODEL.md) · [KPI Catalog](reports/phase_3/PHASE_3_KPI_CATALOG.md) · [Reconciliation](reports/phase_3/PHASE_3_RECONCILIATION.md) · [Performance](reports/phase_3/PHASE_3_PERFORMANCE.md) · [Final Gate](reports/phase_3/PHASE_3_FINAL_GATE.md) |
| **Phase 4** | [Native Power BI Validation](reports/phase_4/PHASE_4_NATIVE_POWER_BI_VALIDATION.md) · [DAX Measure Dictionary](reports/phase_4/PHASE_4_DAX_MEASURE_DICTIONARY.md) · [Dashboard Design](reports/phase_4/PHASE_4_DASHBOARD_DESIGN.md) · [PostgreSQL-to-DAX Reconciliation](reports/phase_4/PHASE_4_POSTGRES_DAX_RECONCILIATION.md) · [Power Query Docs](reports/phase_4/PHASE_4_POWER_QUERY_DOCUMENTATION.md) · [Final Gate](reports/phase_4/PHASE_4_FINAL_GATE.md) |

---

## Project Structure

```text
RapidoPulse/
├── data/                       # Gitignored immutable local raw/interim/processed datasets
├── database/                   # PostgreSQL DDL, least-privilege roles, ETL, validation & BI views
├── excel/                      # Phase 1 9-sheet executive Excel workbook
├── notebooks/                  # Executed Phase 1 business EDA notebook
├── powerbi/                    # Phase 4 Native Power BI Project (RapidoPulse.pbip + TMDL + PBIR)
├── src/rapidopulse/            # Modular Python packages (profiling, validation, eda, db, warehouse, powerbi)
├── reports/phase_0..phase_4/   # 33 analytical reports, 6 native Power BI Desktop screenshots, 16 charts/renders & CSV/JSON artifacts
├── tests/phase_0..phase_4/     # 45 automated pytest tests across all phases
├── requirements.txt
├── pyproject.toml
└── .gitignore
```

## Attribution

Primary dataset: Vishal Deo Prasad, *Bangalore Rapido Ride Services Dataset* (v1, 2024-08-16), Kaggle, licensed under the **MIT License**.
