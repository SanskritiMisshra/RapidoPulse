# RapidoPulse — Phase 4: Native Power BI Dashboard Design Document

**Project**: RapidoPulse — Mobility Intelligence & Operations Analytics Platform  
**Power BI Desktop Version**: `2.161.851.0 (26.12)`  
**Power BI Project Entry Point**: `powerbi/RapidoPulse.pbip` (PBIP v1.0 + TMDL v4.0 Semantic Model + PBIR v4.0 Report)  
**Theme File**: `powerbi/RapidoPulse.Report/StaticResources/RegisteredResources/RapidoPulseBrandTheme.json` (`RapidoPulseNativeYellow`)  
**Canvas Resolution**: `1280 × 720` (16:9 Fit-to-Page native Power BI canvas)

---

## 1. Rapido-Inspired Brand Visual System (`RapidoPulseNativeYellow`)

| Element | Hex Colour | Native Power BI Application |
|---|---|---|
| **Primary Yellow** | `#FFD500` | Active `pageNavigator` tile, primary bar/column/line series, table header accent |
| **Secondary Yellow** | `#FFC400` | Secondary chart accents and neutral thresholds |
| **Main Background** | `#F5F6F8` | Clean light page canvas (`#E5E7EB` outspace) |
| **Card Background** | `#FFFFFF` | White rounded visual cards (`8px` radius, `1px` `#E5E7EB` border) |
| **Sidebar** | `#151515` | Left vertical navigation sidebar (`x=0..180`) with white default nav text & `#FFD500` active pill |
| **Primary Text** | `#202124` | Page headers, KPI callout values (`labelDisplayUnits: None`), data labels |
| **Secondary Text** | `#737373` | Subtitles, card titles, slicer labels |
| **Borders** | `#E5E7EB` | Subtle visual card borders |
| **Completed / Cancelled Status** | `#269B63` / `#E05252` | Semantic good/bad status tokens in theme |

---

## 2. Semantic Model & Interaction Architecture

- **Tables (`8`)**: `fact_rides` (`50,000` rows, Import mode, exact `int64` paise + `Currency.Type` decimal + `fare_band` calculated column), `dim_date` (`61`), `dim_time` (`1,440`), `dim_service` (`5`), `dim_ride_status` (`2`), `dim_payment_method` (`5`), `dim_location` (`13,364`), `_Measures` (`49` DAX measures).
- **Relationships (`7` single-direction)**: `6` active + `1` inactive (`fact_rides.drop_location_key -> dim_location.location_key` activated via `USERELATIONSHIP`).
- **Interactions**: Synchronized Dropdown slicers (`Date Range`, `Service Line`, `Service Category`, `Ride Status`, `Payment Method`, plus `Base Locality` & `Duplicate-Generator Flag` on Page 4), vertical black-and-yellow `pageNavigator`, Locality Drillthrough (`p07_locality_drillthrough` with `filterConfig`), and Report-Page KPI Tooltip (`p08_kpi_tooltip`).

---

## 3. Native Power BI Desktop Report Pages (`131` Visuals — Actual Desktop Captures)

### Page 1 — Executive Overview (`p01_executive_overview`, 21 visuals)
- **6 KPI Cards**: Total Rides (`50,000`), Completed Rides (`44,964`), Cancelled Rides (`5,036`), Completion Rate (`89.93%`), Cancellation Rate (`10.07%`), Gross Booking Value Assumed INR (`₹24,612,983.05`).
- **5 Native Visuals**: Daily Ride Trend (`lineChart`), Completed vs Cancelled (`donutChart`), Passenger vs Parcel Split (`donutChart`), Bookings by Service Category (`clusteredBarChart`), Payment Method Distribution (`clusteredBarChart`, completed rides).

![Native Power BI Desktop — Page 1 Executive Overview](./screenshots/native/01_executive_overview_native.png)

### Page 2 — Revenue & Fare Analysis (`p02_revenue_fare`, 20 visuals)
- **4 KPI Cards**: Gross Completed Value (`₹24,612,983.05`), Base Ride Charge (`₹23,490,488.78`), Miscellaneous Charge (`₹1,122,494.27`), Average Completed Fare (`₹547.39`).
- **6 Native Visuals**: Daily Gross Completed Value (`lineChart`), Base vs Miscellaneous Charge by Service (`columnChart`), Avg Completed Fare by Service (`clusteredBarChart`), Payment Method Gross Value (`clusteredBarChart`), Fare Distribution by Band (`clusteredColumnChart` on `fact_rides[fare_band]`), Service Line Financial Contribution (`donutChart`).

![Native Power BI Desktop — Page 2 Revenue & Fare Analysis](./screenshots/native/02_revenue_fare_analysis_native.png)

### Page 3 — Service Performance (`p03_service_performance`, 21 visuals)
- **4 KPI Cards**: Passenger Mobility Bookings (`42,541`), Parcel Logistics Bookings (`7,459`), Passenger Mobility Share (`85.08%`), Parcel Logistics Share (`14.92%`).
- **7 Native Visuals**: Booking Volume, Completion Rate, Cancellation Rate, Service Line Contribution (`donutChart`), Avg Completed Fare, Avg Completed Distance (`km`), and Avg Completed Duration (`min`) by Service.

![Native Power BI Desktop — Page 3 Service Performance](./screenshots/native/03_service_performance_native.png)

### Page 4 — Locality Intelligence (`p04_locality_intelligence`, 18 visuals — Zero Maps)
- **3 KPI Cards**: Derived Base Localities (`152`), Unique Routes (`49,993`), Duplicate-Generator Localities (`7`).
- **5 Native Visuals**: Top 10 Pickup Localities (`TopN` filter, Drillthrough-enabled), Top 10 Drop Localities (`USERELATIONSHIP`), Normal vs 7 Artifact Localities comparison, Pickup vs Drop Volume Comparison table (separate metrics — never summed as unique rides), and 7 Duplicate-Generator Localities table (`₹2,148,010.29`).

![Native Power BI Desktop — Page 4 Locality Intelligence](./screenshots/native/04_locality_intelligence_native.png)

### Page 5 — Temporal Analysis (`p05_temporal_analysis`, 19 visuals)
- **4 KPI Cards**: Active Dates (`61`), Average Rides per Day (`819.67`), Avg Weekday Rides / Day (`819.47`), Avg Weekend Rides / Day (`820.25`).
- **5 Native Visuals**: Daily Ride Trend (`61` days), Hourly Ride Distribution (`00–23`), Day-of-Week Distribution, Weekday vs Weekend Normalized Avg / Day, and Monthly Coverage table (`2024-06 Partial 14d`, `2024-07 Complete 31d`, `2024-08 Partial 16d`).

![Native Power BI Desktop — Page 5 Temporal Analysis](./screenshots/native/05_temporal_analysis_native.png)

### Page 6 — Data Quality & Anomaly Monitoring (`p06_data_quality`, 22 visuals)
- **5 KPI Cards**: Total Records (`50,000`), Duplicate Ride IDs (`0`), Cancelled Rides (`5,036`), Speed Above 60 km/h (`7,559`), Speed Above 100 km/h (`3,293`).
- **7 Native Visuals**: Quality Flag Summary by Service (`2,296` exact `<3 km/h`), Speed Anomaly Distribution by Service, Cancelled w/ Telemetry (`5,036`), Raw Self-Loop Trips (`4`), Intra-Area Trips (`340`), Data Integrity Summary table, and Synthetic Dataset Limitations callout panel.

![Native Power BI Desktop — Page 6 Data Quality & Anomaly Monitoring](./screenshots/native/06_data_quality_monitoring_native.png)
