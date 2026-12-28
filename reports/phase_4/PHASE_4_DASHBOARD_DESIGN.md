# RapidoPulse — Phase 4: Power BI Dashboard Design Document

**Project**: RapidoPulse — Mobility Intelligence & Operations Analytics Platform  
**Power BI Project Entry Point**: `powerbi/RapidoPulse.pbip` (PBIP v1.0 + TMDL v4.0 Semantic Model + PBIR v4.0 Report)  
**Theme File**: `powerbi/RapidoPulse.Report/StaticResources/RegisteredResources/RapidoPulseBrandTheme.json`  
**Canvas Resolution**: `1280 × 720` (16:9 Fit-to-Page in PBIR) | Rendered High-DPI Verification Screenshots: `1600 × 900`

---

## 1. Visual Design System (`RapidoPulseBrandLight`)

The dashboard adopts a clean, modern **Rapido-branded Yellow & Charcoal Light-Canvas** visual identity featuring a deep charcoal left navigation rail and an airy light-gray content workspace with crisp white rounded cards and high-contrast Rapido Yellow accents:

| Design Token | Hex Value | Usage |
|---|---|---|
| **Left Navigation Sidebar** | `#141518` (gradient `#17181C` → `#111215`) | Persistent dark charcoal sidebar with `rapidoPulse` wordmark, vertical 6-page navigation rail, and subtle skyline/scooter rider illustration |
| **Workspace Canvas** | `#F4F5F7` | Clean off-white report background (`#E5E7EB` outspace) |
| **Card / Panel Surface** | `#FFFFFF` | Pure white rounded containers (`12px`–`16px` radius, `1px solid #E5E7EB` border, soft elevation shadow) |
| **Primary Brand Accent (Rapido Yellow)** | `#FACC15` / `#EAB308` | Active navigation pill, KPI icon badges, primary bar/line/donut series, table header strips |
| **Secondary Series (Deep Charcoal)** | `#111827` / `#141518` | Primary typography, completed-rides trend line, Parcel Logistics donut slice, dark badge icons |
| **Complete Month Pill (Emerald)** | `#D1FAE5` bg / `#065F46` text | Complete calendar month coverage badge (`Jul 2024 — 31/31 days`) |
| **Partial Month & Disclosure Tint (Warm Cream)** | `#FEFCE8` bg / `#FDE68A` border | Partial calendar month badge, inline artifact notes, Key Limitations card, and bottom synthetic-data disclosure banner |
| **Typography** | `Segoe UI` / `Segoe UI Semibold` | Bold dark headings (`#111827`), muted secondary labels (`#6B7280`), tabular numeric alignment |

**Anti-Clutter Guardrails**:
- Zero decorative 3D charts, gauges, or unnecessary visual noise.
- Zero geographic map visuals (`map`, `filledMap`, `azureMap`, `shapeMap`, `arcgisMap`) — programmatically enforced by `validate_powerbi.py`.
- Zero overlapping visual bounding boxes across all `8` pages (`119` visuals verified programmatically).

---

## 2. Semantic Model & Relationship Architecture

- **Tables Imported (`7` star-schema tables + `1` dedicated `_Measures` table = `8` tables)**:
  - `fact_rides` (`50,000` rows, grain = 1 row per `ride_id`)
  - `dim_date` (`61` rows, marked `dataCategory: Time`)
  - `dim_time` (`1,440` rows, `00:00`–`23:59` minute grain)
  - `dim_service` (`5` rows, `Passenger Mobility` vs `Parcel Logistics`)
  - `dim_ride_status` (`2` rows, `completed` vs `cancelled`)
  - `dim_payment_method` (`5` rows, `4` digital rails + `Not Applicable (Cancelled)`)
  - `dim_location` (`13,364` raw locality strings rolling up to `152` derived base Bangalore areas)
  - `_Measures` (`41` documented DAX measures across `6` folders; zero data rows)
- **Relationships (`7` single-direction `many-to-one` relationships)**:
  - `6` active single-direction relationships (`date_key`, `time_key`, `service_key`, `status_key`, `payment_method_key`, `pickup_location_key`).
  - `1` inactive single-direction relationship (`drop_location_key -> dim_location.location_key`) activated strictly on demand via `USERELATIONSHIP` in Drop DAX measures (`[Drop Rides]`, `[Drop Gross Booking Value]`).
  - Zero bi-directional or many-to-many relationships.
- **Hidden Technical Keys**: All `13` surrogate/FK keys (`date_key`, `time_key`, `service_key`, `status_key`, `payment_method_key`, `location_key`, `pickup_location_key`, `drop_location_key`, plus sort helper columns and hidden raw INR/paise base columns) have `isHidden: true`.

---

## 3. Interaction & Navigation Architecture

| Mechanism | Implementation in PBIR | Scope |
|---|---|---|
| **Vertical Sidebar Navigation** | Vertical `pageNavigator` inside the left charcoal sidebar (`x=0..188`) on all `6` visible pages | Instant switching across `Overview`, `Revenue & Fares`, `Service Performance`, `Locality Intelligence`, `Temporal Analysis`, and `Data Quality` |
| **Synchronized Global Slicers** | `syncGroup` bindings: `sync_date` (top-right date selector), `sync_service_line`, `sync_service`, `sync_status`, `sync_payment` | Consistent cross-page filtering across Pages 1, 2, 3, 5, and 6 |
| **Locality-Specific Slicers** | `sync_locality` (`derived_base_locality`), `sync_dup_loc` (`is_duplicate_generator_base_locality`), plus shared `sync_date` & `sync_service_line` | Page 4 — Locality Intelligence |
| **Drillthrough Target** | Hidden Page 7 (`p07_locality_drillthrough` — *Locality Detail*) bound to `dim_location[derived_base_locality]` | Right-click any derived base locality on Page 4 to inspect raw synthetic suffix strings (`Area N`, non-Bangalore suffixes) |
| **Report-Page KPI Tooltip** | Hidden Page 8 (`p08_kpi_tooltip` — *KPI Definitions Tooltip*, `360 × 220`) wired globally in `RapidoPulseBrandTheme.json` | Hover any visual to inspect standardized KPI definitions and synthetic-data disclaimer |

---

## 4. Report Page Specifications & Visual Captures

> **Screenshot Rendering Note**: Because Power BI Desktop (`PBIDesktop.exe`) is not installed on this workstation, the `6` full-resolution (`1600 × 900`) verification screenshots below were deterministically rendered via headless Chrome directly from live PostgreSQL `17.12` `analytics` views queried under the least-privilege `rapidopulse_bi_ro` role, mirroring the exact RapidoPulse Yellow & Charcoal light-canvas brand theme and verified KPI values.

### Page 1 — Executive Overview (`p01_executive_overview`, 20 visuals)
- **7 KPI Cards**: Total Rides (`50,000`), Completed Rides (`44,964`), Cancelled Rides (`5,036`), Completion Rate (`89.93%`), Cancellation Rate (`10.07%`), Gross Completed Value (`INR 24.61M` / `INR 24,612,983.05`), Avg Completed Fare (`INR 547.39`).
- **Core Visuals**: **Passenger vs Parcel Contribution** (Donut + detailed Gross Value cards & 0-paise reconciliation note), **Service-Category Distribution** (Completed vs Cancelled bars + 5-service summary table), **Daily Ride Volume Trend** (61-day Total vs Completed dual-line chart), and bottom disclosure bar.

![Executive Overview](./screenshots/01_executive_overview.png)

### Page 2 — Revenue & Fare Analysis (`p02_revenue_fare_analysis`, 19 visuals)
- **6 KPI Cards**: Gross Completed Value (`INR 24,612,983.05`), Total Recorded Fare (`INR 24,612,983.05`), Base Ride Charge (`INR 23,490,488.78` / `95.44%`), Miscellaneous Charge (`INR 1,122,494.27` / `4.56%`), Avg Completed Fare (`INR 547.39`), Cancelled Fare (`INR 0.00`).
- **Core Visuals**: **Service-Category Gross Fare Contribution** (Base + Misc stacked bars + full Service-Level Fare Reconciliation table), **Completed Fare Band Distribution (INR)**, and **Payment Rail Gross Value (INR Millions)** (`Paytm INR 6.20M`, `GPay INR 6.17M`, `Amazon Pay INR 6.13M`, `QR scan INR 6.11M`; Cash & Card absent in source).

![Revenue & Fare Analysis](./screenshots/02_revenue_fare_analysis.png)

### Page 3 — Service Performance (`p03_service_performance`, 18 visuals)
- **5 KPI Cards**: Passenger Mobility Rides (`42,541` / `85.08%`), Passenger Gross Value (`INR 20.93M` / `85.02%`), Parcel Logistics Rides (`7,459` / `14.92%`), Parcel Gross Value (`INR 3.69M` / `14.98%`), Avg Completed Distance (`25.50 km` / `64.37 min`).
- **Core Visuals**: **Completion Rate by Service (%)**, **Cancellation Rate by Service (%)** (`chi2 p = 0.306`), and full 12-column **Service Performance Scorecard** table with bright Rapido Yellow header.

![Service Performance](./screenshots/03_service_performance.png)

### Page 4 — Locality Intelligence (`p04_locality_intelligence`, 16 visuals — Zero Maps)
- **4 KPI Cards**: Total Pickup Rides (`50,000`), Total Drop Rides via `USERELATIONSHIP` (`50,000`), Top-7 Duplicate-Generator Pickups (`4,429` / `8.86%`), GPS Coordinates Available (`0 / 13,364`).
- **Core Visuals**: **Top 14 Derived Base Localities: Pickup vs Drop** (highlighting all `7` duplicate-generator areas with `2x` pill badges), **7 Duplicate-Generator Base Localities** detail table (Drillthrough ready), and **Bottom Derived Base Localities** table.

![Locality Intelligence](./screenshots/04_locality_intelligence.png)

### Page 5 — Temporal Analysis (`p05_temporal_analysis`, 18 visuals)
- **4 KPI Cards**: Active Calendar Days (`61 Days`), Avg Rides / Active Day (`819.67`), Avg Gross Value / Active Day (`INR 403,491.53`), Temporal Uniformity Tests (`Flat Uniform`: Daily `p = 0.866` | Hourly `p = 0.455`).
- **Core Visuals**: 2×2 analytical grid featuring **Daily Ride Volume (61 Continuous Days)**, **Hourly Distribution (00–23)**, **Normalized Weekday vs Weekend Avg Rides / Day**, and **Month-Level Comparison** (`2024-06 Partial`, `2024-07 Complete`, `2024-08 Partial`).

![Temporal Analysis](./screenshots/05_temporal_analysis.png)

### Page 6 — Data Quality & Anomaly Monitoring (`p06_data_quality`, 18 visuals)
- **6 KPI Cards**: Implausible Speed (`9,855` / `19.71%`), Extreme Speed `> 100 km/h` (`3,293` / `6.59%`), Low Speed `< 3 km/h` (`2,296`), Raw Self-Loops (`4`), Intra-Area Trips (`340`), Cancelled Telemetry (`5,036`).
- **Core Visuals**: **Speed Anomalies by Service** (`> 60 km/h` vs `< 3 km/h`), **Synthetic Data Limitations Summary** warm-cream callout box, and **Complete 12-Flag Non-Destructive Data Quality Monitor** table (`DQF-01` through `DQF-12`).

![Data Quality & Anomaly Monitoring](./screenshots/06_data_quality_monitoring.png)

### Support Pages (Hidden in View Mode — 10 Visuals Combined)
- **Page 7 — Locality Detail (`p07_locality_drillthrough`, 5 visuals)**: Drillthrough page triggered by right-clicking any `derived_base_locality` on Page 4, exposing underlying raw synthetic strings (`original_locality_name`), extracted suffixes (`Area N`), and non-Bangalore suffix flags.
- **Page 8 — KPI Definitions Tooltip (`p08_kpi_tooltip`, 5 visuals)**: Compact `360 × 220` tooltip card providing instant context metrics and the synthetic-data disclosure banner on visual hover.
