# Financial Metric Feasibility Audit — RapidoPulse Phase 0

Machine-readable outputs:
- Service financial summary: [`artifacts/financial_by_service.csv`](artifacts/financial_by_service.csv)
- Payment method summary: [`artifacts/financial_by_payment_method.csv`](artifacts/financial_by_payment_method.csv)
- Full JSON diagnostics: [`artifacts/phase0_primary_audit.json`](artifacts/phase0_primary_audit.json)

## 1. Quoted Fare vs Collected Fare & Cancelled Bookings

| Status | Ride Count | Share (%) | `ride_charge` Populated | `misc_charge` Populated | `total_fare` Populated | `payment_method` Populated |
|---|---:|---:|---:|---:|---:|---:|
| `completed` | 44,964 | 89.928% | 44,964 (100%) | 44,964 (100%) | 44,964 (100%) | 44,964 (100%) |
| `cancelled` | 5,036 | 10.072% | 0 (0%) | 0 (0%) | 0 (0%) | 0 (encoded as literal `"nan"`) |

**Conclusion**: Fare fields are populated **exclusively** for completed rides (`0` cancelled rides carry any fare value). Therefore, `total_fare` structurally behaves as **gross completed / collected customer booking fare**, NOT pre-cancellation quoted fare. There is no cancellation fee column, so lost booking value from cancellations cannot be calculated directly (only estimated via counterfactual average fare, which must be clearly labeled as an estimate if ever modeled).

## 2. Independent Reconciliation Audit

Every completed row (`44,964` rows) was independently checked against the identity `total_fare = ride_charge + misc_charge`:

| Reconciliation Check | Verified Value | Result |
|---|---:|---|
| Sum of `ride_charge` (completed) | `23,490,488.78` | Verified |
| Sum of `misc_charge` (completed) | `1,122,494.27` | Verified |
| Calculated `SUM(ride_charge) + SUM(misc_charge)` | **`24,612,983.05`** | Verified |
| Reported `SUM(total_fare)` | **`24,612,983.05`** | **Exact Match (diff = 0.00)** |
| Row-level matches within `<= 0.01` currency unit | `44,964 / 44,964` (100.00%) | Pass |
| Row-level exact binary float zero diff | `39,837 / 44,964` | 5,127 rows have IEEE 754 noise `<= 2.27e-13` |
| Raw CSV `total_fare` strings with `>2` decimal places | `10,671` rows | Cast to `NUMERIC(10,2)` in Phase 1 ETL |

`ride_charge` accounts for **`95.44%`** of gross completed fare (`23.49M`), and `misc_charge` accounts for **`4.56%`** (`1.12M`).

## 3. Fare vs Distance, Duration & Service-Tier Plausibility

Although arithmetic reconciliation is 100% exact, **economic plausibility fails severely**:

| Relationship (Completed Rides, n = 44,964) | Pearson `r` | Spearman `rho` | Economic Assessment |
|---|---:|---:|---|
| `ride_charge` vs `distance` | `-0.004698` | `-0.004784` | **Completely uncorrelated (implausible)** |
| `total_fare` vs `distance` | `-0.004726` | `-0.004830` | **Completely uncorrelated (implausible)** |
| `total_fare` vs `duration` | `-0.013001` | `-0.013011` | **Completely uncorrelated (implausible)** |
| `misc_charge` vs `ride_charge` | `-0.000794` | — | **Completely uncorrelated** |

- **Implied Fare per km (`total_fare / distance`)**: Ranges from **`1.19/km`** to **`995.80/km`** (median `21.54/km`, mean `43.76/km`, p95 `159.55/km`).
  - **`4,164` completed rides (`9.26%`)** imply fares exceeding **`100/km`** (e.g., ~950 INR for a 1.0 km trip).
  - **`3,050` completed rides (`6.78%`)** imply fares below **`5/km`** (e.g., ~55 INR for a 45 km cab trip).
- **Implied Fare per minute**: Ranges from `0.45/min` to `102.50/min` (median `8.50/min`, mean `12.71/min`).

![Completed Total Fare vs Distance and Implied Fare per km](charts/03_financial_fare_vs_distance.png)

## 4. Service Comparability & Parcel Logistics Audit

| Service | Total Rides | Completed Rides | Cancellation Rate | Gross Total Fare (Assumed INR) | Share of Gross Fare | Mean Ride Charge | Mean Misc Charge | Mean Total Fare | Median Total Fare | Mean Dist (km) | Median Fare/km | Fare–Dist `r` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `bike` | 15,128 | 13,567 | 10.32% | 7,432,783.95 | 30.20% | 522.88 | 24.98 | 547.86 | 542.43 | 25.35 | 21.62 | -0.0097 |
| `auto` | 12,327 | 11,114 | 9.84% | 6,099,731.32 | 24.78% | 523.90 | 24.93 | 548.83 | 549.96 | 25.53 | 21.39 | -0.0131 |
| `cab economy` | 10,202 | 9,148 | 10.33% | 5,006,233.04 | 20.34% | 522.48 | 24.77 | 547.25 | 545.35 | 25.50 | 21.62 | +0.0032 |
| `parcel` | 7,459 | 6,747 | 9.55% | 3,686,514.15 | 14.98% | 521.06 | 25.34 | 546.39 | 543.79 | 25.65 | 21.64 | +0.0140 |
| `bike lite` | 4,884 | 4,388 | 10.16% | 2,387,720.59 | 9.70% | 519.29 | 24.85 | 544.15 | 540.37 | 25.65 | 21.48 | -0.0133 |
| **Total / All** | **50,000** | **44,964** | **10.07%** | **24,612,983.05** | **100.00%** | **522.43** | **24.96** | **547.39** | **544.92** | **25.53** | **21.54** | **-0.0047** |

**Key Findings on Parcel & Service Tiers**:
1. **Numerical parity across services**: Every service — including `bike lite`, `cab economy`, and `parcel` — shares the exact same synthetic `ride_charge ~ U(50, 1000)` and `misc_charge ~ U(0, 50)` distribution (mean total fare `544.15–548.83`). In reality, `cab economy` fares are multiples higher than `bike lite` fares.
2. **Conceptual separation of `parcel`**: Even though the CSV stores parcel fees in `ride_charge`/`total_fare`, **parcel delivery (`14.98%` of gross booking value, `3,686,514.15`) is logistics, not passenger mobility**. Phase 1 modeling MUST classify services into `Passenger Mobility` (`20,926,468.90`, `38,217` completed rides) vs `Parcel Logistics` (`3,686,514.15`, `6,747` completed orders) so passenger AOV/GMV is not silently blended with courier orders.

## 5. Payment Method Financial Breakdown

| Payment Method | Completed Rides | Share of Completed (%) | Gross Total Fare | Share of Gross Fare (%) | Mean Total Fare | Median Total Fare |
|---|---:|---:|---:|---:|---:|---:|
| `Paytm` | 11,315 | 25.16% | 6,201,171.55 | 25.19% | 548.05 | 544.18 |
| `GPay` | 11,268 | 25.06% | 6,171,005.26 | 25.07% | 547.66 | 549.04 |
| `Amazon Pay` | 11,225 | 24.96% | 6,131,641.87 | 24.91% | 546.25 | 542.86 |
| `QR scan` | 11,156 | 24.81% | 6,109,164.37 | 24.82% | 547.61 | 542.78 |

All four rails are uniformly distributed (~25% each) with identical average ticket sizes (`546.25–548.05`). Cash and Card channels are completely absent.

## 6. Revenue Terminology Governance (Mandatory Guardrails)

| Financial Concept | Status | Rationale |
|---|---|---|
| **Gross Completed Booking Value / Gross Fare Value** | **Supported (with synthetic caveat)** | Reconciles exactly (`24,612,983.05` assumed INR) across `44,964` completed rides (`ride_charge + misc_charge`). |
| **Rapido Net Revenue / Platform Commission Revenue** | **UNSUPPORTED — PROHIBITED** | Zero commission/take-rate, subscription-fee (Rapido SaaS captain model), driver payout, incentive, or promo-burn columns exist. |
| **Tax / GST / Net-of-Tax Revenue** | **UNSUPPORTED — PROHIBITED** | No GST rate or tax component column exists. |
| **Unit Economics / Contribution Margin / Surge Pricing** | **UNSUPPORTED — PROHIBITED** | No driver payout, cost structure, or surge multiplier exists; fares are uncorrelated with distance and time of day. |
| **Currency Verification** | **Assumed INR (unencoded)** | No currency code column exists; dashboards must label currency as `INR (Assumed)`. |
