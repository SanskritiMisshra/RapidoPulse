# Business Feasibility Matrix — RapidoPulse Phase 0

Machine-readable matrix: [`artifacts/business_feasibility_matrix.csv`](artifacts/business_feasibility_matrix.csv)

## 1. Classification Criteria

Every required mobility analytics domain is strictly classified using evidence from `rides_data.csv` alone:

- **Supported**: All required entities, keys, and measures exist with realistic domain fidelity and no material caveats.
- **Supported with limitations**: Structural columns exist to compute the KPI reliably in SQL/Python/Power BI, **but** missing context, schema boundaries, or verified synthetic-data artifacts restrict the real-world business inferences that can be drawn.
- **Unsupported**: One or more essential identifiers, attributes, or coordinates are absent from the source; attempting to report the KPI would require fabricating data.

> **Important Audit Note**: Because `rides_data.csv` is empirically proven to be a synthetic dataset with independent uniform sampling across time, distance, duration, and fare, **none** of the 12 domains qualify as unconditionally "Supported" for real-world Rapido business decision-making. Nine domains are **Supported with limitations** (structurally buildable for end-to-end analytics platform engineering with explicit synthetic-data governance disclosures), and three domains are strictly **Unsupported**.

## 2. Feasibility Matrix (All 12 Required Domains)

| # | Business Analytics Domain | Classification | Required Fields | Available Fields in Primary Dataset | Defensible Scope & Key Limitations |
|---:|---|---|---|---|---|
| 1 | **Ride volume analysis** | **Supported with limitations** | `ride_id`, `date`, `time`, `ride_status` | `ride_id`, `date`, `time`, `ride_status` | Exact ride counts (50,000 total; 44,964 completed; 5,036 cancelled) across 61 dates (`2024-06-17` to `2024-08-16`). Limited by uniform synthetic generation (`~820/day`, `chi2 p = 0.866`) and short window (1 full + 2 partial calendar months). |
| 2 | **Service category performance** | **Supported with limitations** | `services`, `ride_status`, `total_fare`, `distance`, `duration` | `services`, `ride_status`, `total_fare`, `distance`, `duration` | Volume share across 5 Rapido categories (`bike` 30.3%, `auto` 24.7%, `cab economy` 20.4%, `parcel` 14.9%, `bike lite` 9.8%) is computable. However, cancellation rates (`9.55%–10.33%`), mean fares (`544–549`), distances (`25.35–25.65 km`), and durations (`64–65 min`) are flat across all services; `parcel` must be segmented from passenger mobility. |
| 3 | **Revenue and fare analysis** | **Supported with limitations** | `ride_charge`, `misc_charge`, `total_fare`, `ride_status`, commission/take-rate, currency | `ride_charge`, `misc_charge`, `total_fare`, `ride_status` | Supports **Gross Completed Booking Value / Gross Fare Value** (`24,612,983.05` assumed INR) and base vs misc split (`95.44%` vs `4.56%`). **Cannot** compute Rapido net revenue, margin, take rate, driver payout, or pricing elasticity (zero fare-distance correlation `r = -0.0047`). |
| 4 | **Pickup and destination analysis** | **Supported with limitations** | `source`, `destination` | `source`, `destination` | Top raw pickup/drop string frequencies can be tallied, but `12,982` pickup × `12,977` drop synthetic labels yield `49,993` distinct routes (`99.99%` occurring only once; max `2` rides/route). Meaningful corridor analysis requires normalizing to the `152` base Bangalore localities (documented as a lossy derived layer). |
| 5 | **Ride distance analysis** | **Supported with limitations** | `distance`, `ride_status`, `services` | `distance`, `ride_status`, `services` | Distance distribution (`1.00–50.00 km`, mean `25.53 km`) is computable; must filter to `completed` rides (since cancelled rides also carry distance). Distance is decoupled from OD route pair, duration, and fare. |
| 6 | **Ride duration analysis** | **Supported with limitations** | `duration`, `ride_status`, `services` | `duration`, `ride_status`, `services` | Duration distribution (`10–119 min`, mean `64.32 min`) is computable on completed rides. Decoupled from distance (`r = 0.0089`), causing `15.12%` of trips to exceed `60 km/h` average speed. |
| 7 | **Peak-hour analysis** | **Supported with limitations** | `time`, `date`, `ride_status` | `time`, `date`, `ride_status` | Hourly binning (`00–23`) and day-part tables work cleanly in SQL/DAX, but hourly demand is statistically uniform (`chi2 = 23.10, p = 0.455`, commute/overnight ratio `1.0215`). Must **not** claim discovered Bangalore rush hours. |
| 8 | **Payment analysis** | **Supported with limitations** | `payment_method`, `total_fare`, `ride_status` | `payment_method`, `total_fare`, `ride_status` | Exact split across 4 digital rails (`Paytm` 25.16%, `GPay` 25.06%, `Amazon Pay` 24.96%, `QR scan` 24.81%) on completed rides. Omission of Cash and Credit/Debit Card limits real-world payment mix validity; cancelled rows require literal `"nan"` cleanup. |
| 9 | **Cancellation analysis** | **Supported with limitations** | `ride_status`, cancellation actor, reason code, cancellation timestamp | `ride_status` | Supports macro cancellation rate (`10.07%`, `5,036` rides) sliced by service, date, and hour. **Unsupported** for root-cause diagnostics: no customer vs driver attribution, no "Driver Not Found" state, no cancellation reasons, no cancellation timestamps, and no cancellation fees. |
| 10 | **Driver performance** | **Unsupported** | `driver_id`, driver rating, acceptance rate, driver cancellations, arrival TAT | **None** | **Zero driver-level fields exist.** No driver/captain identifier, rating, utilization, shift hours, earnings, or driver-side cancellation metrics can be produced. |
| 11 | **Customer behaviour** | **Unsupported** | `customer_id`, customer rating, repeat history, cohort date | **None** | **Zero customer-level fields exist.** Repeat rate, retention, churn, customer lifetime value (LTV), RFM segmentation, and top-customer analysis are impossible. |
| 12 | **Geographic hotspot analysis** | **Unsupported** | `pickup_lat`, `pickup_lon`, `drop_lat`, `drop_lon` (or valid geocodable zones) | `source`, `destination` (synthetic text only) | **No coordinates exist.** Fictional suffixes (`Harbor`, `Cove`, `Dam`, `Mews`, `Cutting`) cannot be geocoded natively, and inventing coordinates violates Phase 0 governance. True spatial heatmaps/hotspots are unsupported without an approved external reference table mapped strictly to the 152 base localities. |

![Service Category Mix and Fare Parity](charts/01_service_mix_and_fare_parity.png)

## 3. Summary Counts

- **Supported (unconditionally)**: `0 / 12`
- **Supported with limitations**: `9 / 12` (Domains 1–9)
- **Unsupported**: `3 / 12` (Domains 10–12: Driver performance, Customer behaviour, Geographic hotspot analysis)
