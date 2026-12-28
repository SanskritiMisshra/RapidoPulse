# RapidoPulse — Phase 1 Recommendations (Engineering, Governance & Operational Readiness)

Because formal statistical testing (`STAT-01` through `STAT-14`) proved that `rides_data.csv` is synthetically generated with flat pricing, flat hourly demand, and a duplicate-list locality bug, **we explicitly refuse to invent fake operational business strategies** (such as "increase surge pricing at 9 AM" or "redeploy drivers to Kothanur"). Instead, these recommendations are strictly grounded in verified evidence and address: (A) Phase 2 Warehouse & BI Architecture, and (B) Production Telemetry Requirements for a Real Mobility Platform.

---

## 1. Phase 2 Data Engineering & BI Architecture Recommendations

1. **Enforce Exact Monetary Types (`NUMERIC(10,2)`) & Automated Reconciliation Gates in PostgreSQL**:
   - Cast `ride_charge`, `misc_charge`, and `total_fare` via integer-paise or `ROUND(..., 2)::NUMERIC(10,2)` to eliminate the `10,671` raw IEEE 754 drift rows.
   - Add a SQL `CHECK` constraint / post-load validation query asserting `ABS(total_fare - (ride_charge + misc_charge)) = 0` on completed rides and `total_fare IS NULL` on cancelled rides.
2. **Isolate Passenger Mobility from Parcel Logistics in `dim_service`**:
   - Add `service_line` (`Passenger Mobility` vs `Parcel Logistics`) so executive passenger GMV (`INR 20.93M`, `85.02%`) and courier delivery value (`INR 3.69M`, `14.98%`) are never silently blended in Power BI KPIs.
3. **Mandate Calendar-Aware Normalization in SQL & DAX**:
   - Include `is_complete_calendar_month` in `dim_date` (`2024-07 = TRUE`; `2024-06` and `2024-08 = FALSE`) and default monthly trend visuals to **Avg Bookings / Active Day** (`805.5–824.3/day`) so partial boundary months never trigger false MoM growth/decline alerts.
   - Normalize all Day-of-Week DAX measures by `DISTINCTCOUNT(dim_date[full_date])` to prevent the 9-weekday vs 8-weekend (`-11.1%`) calendar trap.
4. **Preserve All 50,000 Rows Using Non-Destructive Quality Flags**:
   - Materialize `is_completed`, `is_speed_gt_60_kmh`, `is_speed_implausible`, `is_self_loop_raw`, `is_cancelled_with_telemetry`, `is_synthetic_suffix_source`, and `is_fare_per_km_extreme` in `fact_rides`.
   - Expose a Power BI slicer (`All Records` vs `Kinematically Plausible Completed Rides`) rather than deleting anomalies during ETL.
5. **Normalize `payment_method` Literal `"nan"` Cleanly**:
   - Map all `5,036` raw `"nan"` strings on cancelled bookings to a dedicated `dim_payment_method` member `"Not Applicable (Cancelled)"` and display an explicit visual footnote disclosing that `Cash` and `Card` are absent in the source.
6. **Govern `dim_location` Strictly Without Fabricated Coordinates**:
   - Store both `raw_location_name` (`13,364` values) and `derived_base_locality` (`152` values) alongside `is_synthetic_suffix` and a governance flag identifying the 7 generator-duplicated localities (`Kothanur`, `Ramamurthy Nagar`, `Banaswadi`, `Kalyan Nagar`, `HRBR Layout`, `Hulimavu`, `Gottigere`) so BI users do not misinterpret the 2× frequency cliff as real demand hotspots.

---

## 2. Production Instrumentation Roadmap (What Real Mobility Analytics Requires)

To transition RapidoPulse from a synthetic analytics reference platform to real production mobility decision support, the upstream booking/telemetry schema must capture six missing data domains:

| Priority | Missing Data Domain | Required Production Fields | Business Capability Unlocked |
|---|---|---|---|
| **P0** | **Financial Economics & Take-Rate** | `currency_code`, `captain_payout`, `platform_commission_or_subscription_fee`, `gst_amount`, `promo_discount`, `cancellation_fee` | True Rapido Net Revenue, contribution margin, subsidy burn, and pricing elasticity |
| **P0** | **Cancellation Attribution & Funnel** | `cancelled_by` (`Customer`/`Captain`/`System`), `cancellation_reason_code`, `cancelled_at`, `driver_assigned_at`, `pickup_arrived_at` | Root-cause cancellation reduction, dispatch ETA/TAT SLA monitoring |
| **P1** | **Entity Identifiers** | `customer_id` (hashed), `captain_id` (hashed), `vehicle_id` | Customer retention/cohorts/LTV, captain utilization, acceptance rate, and performance tiers |
| **P1** | **Verified Geospatial Telemetry** | `pickup_lat`, `pickup_lon`, `drop_lat`, `drop_lon`, `h3_res8_pickup`, `h3_res8_drop`, actual GPS route distance | True supply-demand heatmaps, deadhead optimization, and realistic corridor distances |
| **P2** | **Full Payment Rail Coverage** | `Cash`, `UPI`, `Credit Card`, `Debit Card`, `Wallet` + payment settlement status | Accurate cash-collection risk, digital adoption, and captain settlement tracking |
| **P2** | **Multi-Quarter History** | ≥ 12–18 months of daily operational records + weather/holiday calendar | Real seasonality, monsoon impact modeling, and credible demand forecasting |
