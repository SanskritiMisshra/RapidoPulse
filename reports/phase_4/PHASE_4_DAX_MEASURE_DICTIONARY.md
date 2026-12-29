# RapidoPulse — Phase 4: DAX Measure Dictionary

**Project**: RapidoPulse — Mobility Intelligence & Operations Analytics Platform  
**Model Path**: `powerbi/RapidoPulse.SemanticModel/definition/tables/_Measures.tmdl`  
**Source Database**: PostgreSQL `17.12` (`rapidopulse`, schema `analytics`, role `rapidopulse_bi_ro`)  
**Total Measures**: `49` (`48` visible consumer measures + `1` hidden exact-paise base measure) + `2` calculated columns on `fact_rides` (`fare_band`, hidden `fare_band_sort`)  
**Engine Verification**: Compiled and evaluated live inside **Microsoft Power BI Desktop `2.161.851.0`** Analysis Services (`msmdsrv.exe`) with **`0` paise variance**  
**Implicit Measures**: Disabled (`discourageImplicitMeasures` in `model.tmdl`; all fact/dimension columns `summarizeBy: none`)

> **Governance Disclosure**: All monetary measures compute **Gross Completed Booking Value (Assumed INR)** from exact `int64` integer-paise columns (`total_fare_paise`, `base_ride_charge_paise`, `misc_charge_paise`) divided by `100`. Because the underlying MIT-licensed dataset is synthetic and contains zero commission, incentive, or operating cost fields, no platform net-income or take-rate metric is defined.

---

## 1. Measure Architecture & Filter-Context Rules

1. **Booking vs. Completed Separation**:
   - `[Total Rides]` retains all `50,000` bookings (Completed + Cancelled).
   - `[Completed Rides]` explicitly filters `fact_rides[is_completed] = TRUE ()` (`44,964` rows).
   - `[Cancelled Rides]` explicitly filters `fact_rides[is_cancelled] = TRUE ()` (`5,036` rows).
2. **Cancelled-Ride Exclusion from Financial & Telemetry Averages**:
   - `[Gross Completed Booking Value]`, `[Base Ride Charge]`, `[Miscellaneous Charge]`, `[Average Completed Fare]`, `[Avg Completed Distance (km)]`, and `[Avg Completed Duration (min)]` all explicitly restrict to `fact_rides[is_completed] = TRUE ()`.
   - `[Cancelled Recorded Fare]` independently confirms `INR 0.00` across all `5,036` cancelled bookings.
3. **Exact Integer-Paise Financial Precision**:
   - Monetary sums aggregate `BIGINT` (`int64`) paise columns before dividing by `100`, eliminating IEEE-754 floating-point drift (which affected `10,671` raw CSV rows).
4. **Role-Playing Locality Safety (Zero Double-Counting)**:
   - `fact_rides[pickup_location_key] -> dim_location[location_key]` is the single **active** relationship (`[Pickup Rides]`).
   - `fact_rides[drop_location_key] -> dim_location[location_key]` is **inactive** and explicitly activated via `USERELATIONSHIP` inside `[Drop Rides]` and `[Drop Gross Booking Value]`.
5. **Partial-Month & Calendar-Occurrence Normalization**:
   - `[Avg Rides per Active Day]` and `[Avg Gross Booking Value per Active Day]` divide by `DISTINCTCOUNT ( dim_date[actual_date] )`, neutralizing the partial June (`14` days) / August (`16` days) vs. complete July (`31` days) boundary distortion and the `9`-weekday vs. `8`-weekend occurrence imbalance.

---

## 2. Complete DAX Measure Catalog (41 Measures)

### Folder `01 Executive` (5 Measures)

| Measure Name | Format | DAX Expression | Business Definition & Filter Rule | PostgreSQL Validation Reference |
|---|---|---|---|---|
| **Total Rides** | `#,##0` | `COUNTROWS ( fact_rides )` | Total ride and parcel bookings across all statuses (`50,000` overall). Retains cancelled bookings in total volume. | `analytics.vw_executive_ride_summary.total_bookings` |
| **Completed Rides** | `#,##0` | `CALCULATE ( COUNTROWS ( fact_rides ), fact_rides[is_completed] = TRUE () )` | Completed ride and parcel bookings only (`44,964` overall). | `analytics.vw_executive_ride_summary.completed_bookings` |
| **Cancelled Rides** | `#,##0` | `CALCULATE ( COUNTROWS ( fact_rides ), fact_rides[is_cancelled] = TRUE () )` | Cancelled bookings only (`5,036` overall). | `analytics.vw_executive_ride_summary.cancelled_bookings` |
| **Completion Rate** | `0.00%` | `DIVIDE ( [Completed Rides], [Total Rides] )` | Share of total bookings successfully completed (`89.93%` overall). | `analytics.vw_executive_ride_summary.completion_rate_pct` |
| **Cancellation Rate** | `0.00%` | `DIVIDE ( [Cancelled Rides], [Total Rides] )` | Share of total bookings cancelled (`10.07%` overall). | `analytics.vw_executive_ride_summary.cancellation_rate_pct` |

### Folder `02 Financial (Gross Booking Value)` (9 Measures)

| Measure Name | Format | DAX Expression | Business Definition & Filter Rule | PostgreSQL Validation Reference |
|---|---|---|---|---|
| **Gross Completed Booking Value (Paise)** *(Hidden)* | `#,##0` | `CALCULATE ( SUM ( fact_rides[total_fare_paise] ), fact_rides[is_completed] = TRUE () )` | Exact integer-paise Gross Completed Booking Value (`2,461,298,305` paise). Internal exact-precision base measure. | `analytics.vw_executive_ride_summary.gross_completed_booking_value_paise` |
| **Gross Completed Booking Value** | `"INR "#,##0.00` | `DIVIDE ( [Gross Completed Booking Value (Paise)], 100 )` | Gross Completed Booking Value in Assumed INR (`INR 24,612,983.05`). Excludes cancelled bookings. | `analytics.vw_executive_ride_summary.gross_completed_booking_value_inr` |
| **Total Recorded Fare** | `"INR "#,##0.00` | `DIVIDE ( SUM ( fact_rides[total_fare_paise] ), 100 )` | Total recorded customer fare across all rows (`INR 24,612,983.05`; equals Gross Completed Booking Value because cancelled fare = `INR 0.00`). | `analytics.vw_executive_ride_summary.total_recorded_fare_inr` |
| **Base Ride Charge** | `"INR "#,##0.00` | `DIVIDE ( CALCULATE ( SUM ( fact_rides[base_ride_charge_paise] ), fact_rides[is_completed] = TRUE () ), 100 )` | Completed-ride base ride charge in Assumed INR (`INR 23,490,488.78`; `95.44%`). | `analytics.vw_executive_ride_summary.completed_base_ride_charge_inr` |
| **Miscellaneous Charge** | `"INR "#,##0.00` | `DIVIDE ( CALCULATE ( SUM ( fact_rides[misc_charge_paise] ), fact_rides[is_completed] = TRUE () ), 100 )` | Completed-ride miscellaneous surcharges in Assumed INR (`INR 1,122,494.27`; `4.56%`). | `analytics.vw_executive_ride_summary.completed_misc_charge_inr` |
| **Cancelled Recorded Fare** | `"INR "#,##0.00` | `COALESCE ( DIVIDE ( CALCULATE ( SUM ( fact_rides[total_fare_paise] ), fact_rides[is_cancelled] = TRUE () ), 100 ), 0 )` | Recorded fare on cancelled bookings (`INR 0.00`; zero cancelled billing leakage). | `analytics.vw_executive_ride_summary.cancelled_recorded_fare_paise` |
| **Average Completed Fare** | `"INR "#,##0.00` | `DIVIDE ( [Gross Completed Booking Value], [Completed Rides] )` | Average gross fare per completed booking (`INR 547.39`). Denominator strictly excludes cancelled bookings. | `analytics.vw_executive_ride_summary.avg_completed_fare_inr` |
| **Base Charge Share** | `0.00%` | `DIVIDE ( [Base Ride Charge], [Gross Completed Booking Value] )` | Base ride charge proportion of Gross Completed Booking Value (`95.44%`). | `analytics.vw_executive_ride_summary` (`base / gross`) |
| **Misc Charge Share** | `0.00%` | `DIVIDE ( [Miscellaneous Charge], [Gross Completed Booking Value] )` | Miscellaneous charge proportion of Gross Completed Booking Value (`4.56%`). | `analytics.vw_executive_ride_summary` (`misc / gross`) |

### Folder `03 Service Performance` (9 Measures)

| Measure Name | Format | DAX Expression | Business Definition & Filter Rule | PostgreSQL Validation Reference |
|---|---|---|---|---|
| **Gross Booking Value Share** | `0.00%` | `DIVIDE ( [Gross Completed Booking Value], CALCULATE ( [Gross Completed Booking Value], ALLSELECTED ( dim_service ) ) )` | Filter-context-safe share of Gross Completed Booking Value across selected service categories. | `analytics.vw_service_category_performance.gross_booking_value_share_pct` |
| **Passenger Mobility Rides** | `#,##0` | `CALCULATE ( [Total Rides], dim_service[service_line] = "Passenger Mobility" )` | Total Passenger Mobility bookings (`bike`, `auto`, `cab economy`, `bike lite` = `42,541`). | `analytics.vw_service_line_performance` |
| **Parcel Logistics Rides** | `#,##0` | `CALCULATE ( [Total Rides], dim_service[service_line] = "Parcel Logistics" )` | Total Parcel Logistics bookings (`parcel` = `7,459`). | `analytics.vw_service_line_performance` |
| **Passenger Gross Booking Value** | `"INR "#,##0.00` | `CALCULATE ( [Gross Completed Booking Value], dim_service[service_line] = "Passenger Mobility" )` | Passenger Mobility Gross Completed Booking Value (`INR 20,926,468.90`). | `analytics.vw_service_line_performance` |
| **Parcel Gross Booking Value** | `"INR "#,##0.00` | `CALCULATE ( [Gross Completed Booking Value], dim_service[service_line] = "Parcel Logistics" )` | Parcel Logistics Gross Completed Booking Value (`INR 3,686,514.15`). | `analytics.vw_service_line_performance` |
| **Passenger Value Share** | `0.00%` | `DIVIDE ( [Passenger Gross Booking Value], [Gross Completed Booking Value] )` | Passenger Mobility share of Gross Completed Booking Value (`85.02%`). | `analytics.vw_service_line_performance` |
| **Parcel Value Share** | `0.00%` | `DIVIDE ( [Parcel Gross Booking Value], [Gross Completed Booking Value] )` | Parcel Logistics share of Gross Completed Booking Value (`14.98%`). | `analytics.vw_service_line_performance` |
| **Avg Completed Distance (km)** | `#,##0.00` | `CALCULATE ( AVERAGE ( fact_rides[distance_km] ), fact_rides[is_completed] = TRUE () )` | Mean completed-ride distance (`25.50 km` overall); excludes cancelled telemetry. | `analytics.vw_executive_ride_summary.avg_completed_distance_km` |
| **Avg Completed Duration (min)** | `#,##0.00` | `CALCULATE ( AVERAGE ( fact_rides[duration_min] ), fact_rides[is_completed] = TRUE () )` | Mean completed-ride duration (`64.37 min` overall); excludes cancelled telemetry. | `analytics.vw_executive_ride_summary.avg_completed_duration_min` |

### Folder `04 Locality Intelligence` (5 Measures)

| Measure Name | Format | DAX Expression | Business Definition & Filter Rule | PostgreSQL Validation Reference |
|---|---|---|---|---|
| **Pickup Rides** | `#,##0` | `[Total Rides]` | Pickup count via active `fact_rides[pickup_location_key] -> dim_location[location_key]` (`50,000`). | `analytics.vw_pickup_drop_locality_analysis.pickup_bookings` |
| **Drop Rides** | `#,##0` | `CALCULATE ( [Total Rides], USERELATIONSHIP ( fact_rides[drop_location_key], dim_location[location_key] ) )` | Drop count activating inactive `drop_location_key` relationship (`50,000`; prevents double counting). | `analytics.vw_pickup_drop_locality_analysis.drop_bookings` |
| **Net Pickup vs Drop Flow** | `+#,##0;-#,##0;0` | `[Pickup Rides] - [Drop Rides]` | Locality origin-minus-destination net balance. | `analytics.vw_pickup_drop_locality_analysis.net_pickup_minus_drop` |
| **Drop Gross Booking Value** | `"INR "#,##0.00` | `CALCULATE ( [Gross Completed Booking Value], USERELATIONSHIP ( fact_rides[drop_location_key], dim_location[location_key] ) )` | Gross Completed Booking Value attributed to drop locality via `USERELATIONSHIP`. | `analytics.vw_pickup_drop_locality_analysis.drop_gross_booking_value_inr` |
| **Duplicate-Generator Locality Pickups** | `#,##0` | `CALCULATE ( [Pickup Rides], dim_location[is_duplicate_generator_base_locality] = TRUE () )` | Pickup volume originating from the `7` generator-duplicated base localities (`4,429` pickups = `8.86%`). | `analytics.dim_location` + `analytics.fact_rides` |

### Folder `05 Temporal Analysis` (3 Measures)

| Measure Name | Format | DAX Expression | Business Definition & Filter Rule | PostgreSQL Validation Reference |
|---|---|---|---|---|
| **Active Calendar Days** | `#,##0` | `DISTINCTCOUNT ( dim_date[actual_date] )` | Distinct calendar dates in active filter context (`61` overall; `14` Jun, `31` Jul, `16` Aug). | `analytics.vw_daily_ride_distribution` |
| **Avg Rides per Active Day** | `#,##0.00` | `DIVIDE ( [Total Rides], [Active Calendar Days] )` | Active-day normalized booking rate (`819.67 / day`). Prevents partial-month distortion. | `analytics.vw_daily_ride_distribution` |
| **Avg Gross Booking Value per Active Day** | `"INR "#,##0.00` | `DIVIDE ( [Gross Completed Booking Value], [Active Calendar Days] )` | Active-day normalized Gross Completed Booking Value (`INR 403,491.53 / day`). | `analytics.vw_gross_completed_booking_value.avg_gross_booking_value_per_active_day_inr` |

### Folder `06 Data Quality & Governance` (10 Measures)

| Measure Name | Format | DAX Expression | Business Definition & Filter Rule | PostgreSQL Validation Reference |
|---|---|---|---|---|
| **Implausible Speed Rides** | `#,##0` | `CALCULATE ( COUNTROWS ( fact_rides ), fact_rides[is_speed_implausible] = TRUE () )` | Bookings with implied speed `< 3 km/h` or `> 60 km/h` (`9,855` rows; `19.71%`). | `analytics.vw_data_quality_monitoring` (`DQF-01`) |
| **Implausible Speed Rate** | `0.00%` | `DIVIDE ( [Implausible Speed Rides], [Total Rides] )` | Share of bookings flagged as implausible speed (`19.71%`). | `analytics.vw_data_quality_monitoring` (`DQF-01`) |
| **Speed > 60 km/h Rides** | `#,##0` | `CALCULATE ( COUNTROWS ( fact_rides ), fact_rides[is_speed_gt_60_kmh] = TRUE () )` | Bookings with urban implied speed `> 60 km/h` (`7,559` rows; `15.12%`). | `analytics.vw_data_quality_monitoring` (`DQF-02`) |
| **Extreme Speed (>100 km/h) Rides** | `#,##0` | `CALCULATE ( COUNTROWS ( fact_rides ), fact_rides[is_speed_extreme_gt_100_kmh] = TRUE () )` | Bookings with extreme speed `> 100 km/h` (`3,293` rows; `6.59%`). | `analytics.vw_data_quality_monitoring` (`DQF-03`) |
| **Low Speed (<3 km/h) Rides** | `#,##0` | `CALCULATE ( COUNTROWS ( fact_rides ), fact_rides[is_speed_low_lt_3_kmh] = TRUE () )` | Bookings strictly `< 3.00 km/h` using exact PostgreSQL decimal math (`2,296` rows; `4.59%`). | `analytics.vw_data_quality_monitoring` (`DQF-04`) |
| **Raw Self-Loop Rides** | `#,##0` | `CALCULATE ( COUNTROWS ( fact_rides ), fact_rides[is_self_loop_raw] = TRUE () )` | Identical raw pickup and drop locality strings (`4` rows; `0.01%`). | `analytics.vw_data_quality_monitoring` (`DQF-05`) |
| **Intra-Area (Base Locality) Rides** | `#,##0` | `CALCULATE ( COUNTROWS ( fact_rides ), fact_rides[is_self_loop_base_locality] = TRUE () )` | Identical derived base Bangalore locality (`340` rows; `0.68%`). | `analytics.vw_data_quality_monitoring` (`DQF-06`) |
| **Cancelled Rides with Telemetry** | `#,##0` | `CALCULATE ( COUNTROWS ( fact_rides ), fact_rides[is_cancelled_with_telemetry] = TRUE () )` | Cancelled bookings retaining non-zero distance and duration telemetry (`5,036` rows; `10.07%`). | `analytics.vw_data_quality_monitoring` (`DQF-07`) |
| **Extreme Fare-per-km Rides** | `#,##0` | `CALCULATE ( COUNTROWS ( fact_rides ), fact_rides[is_fare_per_km_extreme] = TRUE () )` | Completed rides with fare-per-km `> 100` or `< 5 INR/km` (`7,214` rows; `14.43%`). | `analytics.vw_data_quality_monitoring` (`DQF-12`) |
| **Synthetic Governance Banner** | *(Text)* | `"RapidoPulse uses a simulated Rapido-style dataset for independent analytical and educational purposes. It does not represent actual Rapido operational data."` | Standardized synthetic-data disclosure string displayed on report banners and tooltips. | Phase 0–4 Governance Charter |
| **Passenger Mobility Share** | `0.00%` | `DIVIDE ( [Passenger Mobility Rides], [Total Rides] )` | Passenger Mobility share of total bookings (`85.08%`). | `analytics.vw_service_line_performance` |
| **Parcel Logistics Share** | `0.00%` | `DIVIDE ( [Parcel Logistics Rides], [Total Rides] )` | Parcel Logistics share of total bookings (`14.92%`). | `analytics.vw_service_line_performance` |
| **Derived Base Localities** | `#,##0` | `DISTINCTCOUNT ( dim_location[derived_base_locality] )` | Distinct derived Bangalore base localities (`152`). | `analytics.dim_location` |
| **Unique Routes** | `#,##0` | `COUNTROWS ( SUMMARIZE ( fact_rides, fact_rides[pickup_location_key], fact_rides[drop_location_key] ) )` | Distinct raw origin-destination locality pairs (`49,993`). | `analytics.fact_rides` |
| **Duplicate-Generator Localities** | `#,##0` | `CALCULATE ( DISTINCTCOUNT ( dim_location[derived_base_locality] ), dim_location[is_duplicate_generator_base_locality] = TRUE () )` | Distinct base localities carrying the ~2x synthetic generator artifact (`7`). | `analytics.dim_location` |
| **Avg Weekday Rides per Day** | `#,##0.00` | `DIVIDE ( CALCULATE ( [Total Rides], dim_date[is_weekend] = FALSE () ), CALCULATE ( [Active Calendar Days], dim_date[is_weekend] = FALSE () ) )` | Normalized average bookings per weekday (`819.47` across `45` weekdays). | `analytics.dim_date` + `analytics.fact_rides` |
| **Avg Weekend Rides per Day** | `#,##0.00` | `DIVIDE ( CALCULATE ( [Total Rides], dim_date[is_weekend] = TRUE () ), CALCULATE ( [Active Calendar Days], dim_date[is_weekend] = TRUE () ) )` | Normalized average bookings per weekend day (`820.25` across `16` weekend days). | `analytics.dim_date` + `analytics.fact_rides` |
| **Duplicate Ride IDs** | `#,##0` | `COUNTROWS ( fact_rides ) - DISTINCTCOUNT ( fact_rides[ride_id] )` | Duplicate `ride_id` audit control (`0`). | `analytics.fact_rides` |

---

*Machine-readable export*: `reports/phase_4/artifacts/dax_measure_catalog.csv`
