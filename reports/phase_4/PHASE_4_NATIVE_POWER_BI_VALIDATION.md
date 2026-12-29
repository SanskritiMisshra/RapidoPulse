# RapidoPulse — Phase 4: Native Power BI Desktop Validation Report

**Project**: RapidoPulse — Mobility Intelligence & Operations Analytics Platform  
**Power BI Desktop Installation**: `D:\Program Files\Microsoft Power BI Desktop\bin\PBIDesktop.exe`  
**Verified Power BI Desktop Version**: `2.161.851.0 (26.12)` (x64, December 2026 release)  
**Project Entry Point**: `powerbi/RapidoPulse.pbip` (PBIP v1.0 + TMDL v4.0 + PBIR v4.0)  
**PostgreSQL Backend**: PostgreSQL `17.12` (`localhost:5432`, database `rapidopulse`, schema `analytics`, role `rapidopulse_bi_ro`)  
**Storage & Refresh Mode**: **Import Mode** (50,000-row star schema refreshed on demand from PostgreSQL — NOT real-time DirectQuery)

---

## 1. Real Defects Discovered & Fixed During Live Power BI Desktop Validation

Opening `powerbi/RapidoPulse.pbip` directly inside Microsoft Power BI Desktop `2.161.851.0` surfaced five real schema and runtime issues that static JSON validation alone could not catch. Every defect was diagnosed from actual Power BI Desktop error traces or live canvas inspection and resolved at the root cause:

| # | Defect Observed in Power BI Desktop `2.161.851.0` | Root Cause | Resolution Applied | Verification Status |
|---|---|---|---|:---:|
| 1 | `DataModelLoadFailed`: *"Property 'description' is unknown and is not expected in the situation it appears"* (`SingleColumnRelationship`) | TMDL `///` doc-comments serialize to the TOM `Description` property, which `SingleColumnRelationship` does not support | Removed `///` doc-comments from `relationships.tmdl` and `expressions.tmdl`; updated `PgHost` to `"localhost"` | **FIXED & VERIFIED** |
| 2 | PBIR load error: *"Required property 'layoutOptimization' was not included in the root property of report.json"* | Power BI Desktop `2.161` requires explicit `"layoutOptimization": "None"` and `resourcePackages` registration in `report.json`, `visualContainerObjects` (not legacy `vcObjects`), and omitting `"visibility": "Visible"` on visible pages | Updated `src/rapidopulse/powerbi/pbir_builder.py` to emit schema-exact PBIR (`report.json`, `page.json`, `visual.json`, Drillthrough `filterConfig`) | **FIXED & VERIFIED** |
| 3 | Page 2 visual `p02_ch_base_misc` displayed *"To see this custom visual, add it to this report first: stackedColumnChart"* | Native Power BI Stacked Column Chart uses internal `visualType: "columnChart"` (not `"stackedColumnChart"`) | Switched `p02_ch_base_misc` to `"columnChart"` and updated theme `visualStyles` | **FIXED & VERIFIED** |
| 4 | KPI cards initially auto-abbreviated (`50K`, `45K`, `₹24.61M`) with clipped bottom category labels; slicers rendered as clipped lists; raw SQL column names appeared on axes | Default `card` `labelDisplayUnits`, `categoryLabels`, default slicer list mode, and default axis titles | Configured `labelDisplayUnits: 1D` (None), `categoryLabels.show: false`, Dropdown slicers, clean axis titles, and solid `#151515` sidebar with `#FFD500` active `pageNavigator` fill | **FIXED & VERIFIED** |
| 5 | After PostgreSQL refresh and save, Power BI Desktop typed hidden `*_inr` columns as `double` | Power Query's `PostgreSQL.Database` connector maps PostgreSQL `NUMERIC(10,2)` to M `number` unless explicitly cast | Added `Table.TransformColumnTypes(..., Currency.Type)` in `fact_rides.tmdl` (while all financial DAX measures aggregate exact `int64` `*_paise` columns) | **FIXED & VERIFIED** |

---

## 2. Live Power BI Desktop VertiPaq / Analysis Services Engine Verification

Connected directly to Power BI Desktop's live Analysis Services engine (`msmdsrv.exe`, local port `50315`) using `Microsoft.PowerBI.AdomdClient.dll` after refreshing live data from PostgreSQL as `rapidopulse_bi_ro`.

### A. Live VertiPaq Table Row Counts (`8 / 8` Tables Loaded)

| Model Table | Storage Mode | Live VertiPaq Row Count | PostgreSQL `analytics` Row Count | Status |
|---|---|---:|---:|:---:|
| `fact_rides` | Import | `50,000` | `50,000` | **PASS** |
| `dim_date` | Import | `61` | `61` | **PASS** |
| `dim_time` | Import | `1,440` | `1,440` | **PASS** |
| `dim_service` | Import | `5` | `5` | **PASS** |
| `dim_ride_status` | Import | `2` | `2` | **PASS** |
| `dim_payment_method` | Import | `5` | `5` | **PASS** |
| `dim_location` | Import | `13,364` | `13,364` | **PASS** |
| `_Measures` | Import (`Table.FromRows`) | `1` *(measure container)* | — | **PASS** |

### B. Live Native DAX `EVALUATE` Reconciliation Against PostgreSQL (`0` Paise Variance)

| DAX Measure Evaluated Live in Power BI Desktop | Live VertiPaq DAX Result | PostgreSQL `analytics` Reference | Paise Variance | Status |
|---|---:|---:|---:|:---:|
| `[Total Rides]` | `50,000` | `50,000` | — | **PASS** |
| `[Completed Rides]` | `44,964` | `44,964` | — | **PASS** |
| `[Cancelled Rides]` | `5,036` | `5,036` | — | **PASS** |
| `[Completion Rate]` | `89.93%` (`0.89928`) | `89.93%` | — | **PASS** |
| `[Cancellation Rate]` | `10.07%` (`0.10072`) | `10.07%` | — | **PASS** |
| `[Gross Completed Booking Value (Paise)]` | `2,461,298,305` | `2,461,298,305` | `0` | **PASS** |
| `[Gross Completed Booking Value]` | `₹24,612,983.05` | `₹24,612,983.05` | `0` | **PASS** |
| `[Total Recorded Fare]` | `₹24,612,983.05` | `₹24,612,983.05` | `0` | **PASS** |
| `[Base Ride Charge]` | `₹23,490,488.78` | `₹23,490,488.78` | `0` | **PASS** |
| `[Miscellaneous Charge]` | `₹1,122,494.27` | `₹1,122,494.27` | `0` | **PASS** |
| `[Cancelled Recorded Fare]` | `₹0.00` | `₹0.00` | `0` | **PASS** |
| `[Average Completed Fare]` | `₹547.39` (`547.3931`) | `₹547.39` | — | **PASS** |
| `[Passenger Mobility Rides]` / `[Share]` | `42,541` (`85.08%`) | `42,541` (`85.08%`) | — | **PASS** |
| `[Parcel Logistics Rides]` / `[Share]` | `7,459` (`14.92%`) | `7,459` (`14.92%`) | — | **PASS** |
| `[Passenger Gross Booking Value]` | `₹20,926,468.90` | `₹20,926,468.90` | `0` | **PASS** |
| `[Parcel Gross Booking Value]` | `₹3,686,514.15` | `₹3,686,514.15` | `0` | **PASS** |
| `[Pickup Rides]` / `[Drop Rides]` (`USERELATIONSHIP`) | `50,000` / `50,000` | `50,000` / `50,000` | `0` | **PASS** |
| `[Drop Gross Booking Value]` (`USERELATIONSHIP`) | `₹24,612,983.05` | `₹24,612,983.05` | `0` | **PASS** |
| `TOPN(3)` Drop Localities (`USERELATIONSHIP`) | `Hulimavu 676`, `Ramamurthy Nagar 666`, `Gottigere 649` | Exact match | — | **PASS** |
| `[Derived Base Localities]` / `[Unique Routes]` / `[Dup-Gen]` | `152` / `49,993` / `7` | `152` / `49,993` / `7` | — | **PASS** |
| `[Active Calendar Days]` / `[Avg/Day]` / `[WD]` / `[WE]` | `61` / `819.67` / `819.47` / `820.25` | Exact match | — | **PASS** |
| `[Duplicate Ride IDs]` / `[Implausible]` / `[>60]` / `[>100]` / `[<3]` | `0` / `9,855` / `7,559` / `3,293` / `2,296` | Exact match | — | **PASS** |
| `[Raw Self-Loop]` / `[Intra-Area]` / `[Cancelled w/ Telemetry]` | `4` / `340` / `5,036` | Exact match | — | **PASS** |
| `fact_rides[fare_band]` Calculated Column Sum | `6,022 + 9,567 + 9,380 + 9,431 + 10,564 = 44,964` | `44,964` completed rides | — | **PASS** |

---

## 3. Native Validation Checklist (`PASS` / `FAIL` / `NOT VERIFIED`)

| # | Validation Control | Status | Evidence |
|---|---|:---:|---|
| 1 | PBIP opens cleanly in Power BI Desktop `2.161.851.0` without errors | **PASS** | Opened and saved natively (`RapidoPulse.pbip`) with `0` load errors |
| 2 | PostgreSQL `rapidopulse_bi_ro` credentials authenticate cleanly | **PASS** | Authenticated via Power BI Database credentials (`localhost:5432;rapidopulse`); zero passwords stored in repo |
| 3 | All `8` semantic model tables load cleanly | **PASS** | Verified live in VertiPaq (`50,000` fact rows + `6` dimensions + `_Measures`) |
| 4 | All `7` single-direction relationships (`6` active + `1` inactive drop) behave correctly | **PASS** | Live `USERELATIONSHIP` DAX query returned exact distinct Pickup vs Drop counts (`Hulimavu`: `620` pickup vs `676` drop) |
| 5 | All `49` DAX measures compile and evaluate cleanly | **PASS** | Evaluated live via ADOMD against Power BI Desktop's Analysis Services instance |
| 6 | All `6` visible report pages render natively in Power BI Desktop | **PASS** | Captured `6` actual Power BI Desktop window screenshots under `reports/phase_4/screenshots/native/` |
| 7 | Zero broken visuals or missing field references across all `131` visuals | **PASS** | Visual inspection of all `6` native screenshots + `validate_pbip_project() == True` |
| 8 | Zero-paise financial reconciliation against PostgreSQL `analytics` | **PASS** | `0` paise variance (`2,461,298,305` paise = `₹24,612,983.05`) |
| 9 | Synthetic-data disclaimer visibly displayed on every page | **PASS** | Confirmed visible in all `6` native Power BI Desktop screenshots |
| 10 | Native `powerbi/RapidoPulse.pbix` saved from Power BI Desktop | **NOT VERIFIED** | `powerbi/RapidoPulse.pbip` was natively saved from Power BI Desktop; `powerbi/RapidoPulse.pbix` requires a manual **File → Save as → Power BI files (*.pbix)** export from Power BI Desktop (never created by renaming another file) |
| 11 | Interactive right-click Locality Drillthrough, hover KPI Tooltip, and live multi-page slicer UI clicks | **NOT VERIFIED** | Configured in PBIR (`syncGroup`, `pageBinding: Drillthrough` + `filterConfig`, `pageBinding: Tooltip` + theme `visualTooltip`) and visible on canvas (`All ▾` dropdowns + `Locality Detail (Drillthrough)` tab); manual interactive mouse-click walkthrough inside Power BI Desktop left to final operator check |

---

## 4. Actual Power BI Desktop Screenshots (`reports/phase_4/screenshots/native/`)

All six images below are **actual native Microsoft Power BI Desktop `2.161.851.0` window captures** (not HTML/Chrome mockups):

- **Page 1 — Executive Overview**: `./screenshots/native/01_executive_overview_native.png`
- **Page 2 — Revenue & Fare Analysis**: `./screenshots/native/02_revenue_fare_analysis_native.png`
- **Page 3 — Service Performance**: `./screenshots/native/03_service_performance_native.png`
- **Page 4 — Locality Intelligence**: `./screenshots/native/04_locality_intelligence_native.png`
- **Page 5 — Temporal Analysis**: `./screenshots/native/05_temporal_analysis_native.png`
- **Page 6 — Data Quality & Anomaly Monitoring**: `./screenshots/native/06_data_quality_monitoring_native.png`
