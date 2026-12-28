# RapidoPulse — Phase 1 Business EDA Findings

**Dataset Audited**: `data/raw/primary/rides_data.csv` (`50,000` rows × `13` columns; MIT License; SHA-256 verified immutable)  
**Machine-Readable Summary**: [`artifacts/phase1_eda_summary.json`](artifacts/phase1_eda_summary.json)  
**Executive Excel Deliverable**: [`../../excel/RapidoPulse_Business_Analytics.xlsx`](../../excel/RapidoPulse_Business_Analytics.xlsx)  
**Interactive Notebook**: [`../../notebooks/01_business_eda.ipynb`](../../notebooks/01_business_eda.ipynb)

> **Mandatory Governance Disclosure**: All monetary amounts below represent **Gross Completed Booking Value (Assumed INR)** — **NOT** Rapido net revenue, platform commission, or profit. The underlying Kaggle dataset is empirically verified as synthetic; all `50,000` records are retained using non-destructive quality flags.

---

## 1. Executive Overview

| KPI | Verified Value | Filter / Calculation Basis |
|---|---:|---|
| **Total Bookings** | **50,000** | All rows retained (`2024-06-17` to `2024-08-16`, `61` continuous days) |
| **Completed Bookings** | **44,964** (`89.93%`) | `ride_status = 'completed'` |
| **Cancelled Bookings** | **5,036** (`10.07%`) | `ride_status = 'cancelled'` |
| **Total Recorded Fare (All Bookings)** | **INR 24,612,983.05** | Exact integer-paise sum across all 50,000 rows (`2,461,298,305` paise) |
| **Completed-Ride Gross Fare Value** | **INR 24,612,983.05** | Exact integer-paise sum across 44,964 completed rides (**NOT net revenue**) |
| **Cancelled-Booking Recorded Fare** | **INR 0.00** | Confirmed zero fare leakage on all 5,036 cancelled bookings |
| **Base Ride Charge / Misc Charge** | **INR 23,490,488.78** (`95.44%`) / **INR 1,122,494.27** (`4.56%`) | Reconciles to exact `0` paise variance (`2,349,048,878 + 112,249,427 = 2,461,298,305`) |
| **Average / Median Completed Fare** | **INR 547.39** / **INR 544.92** | Denominator = `44,964` completed bookings |
| **Average Completed Distance / Duration** | **25.50 km** / **64.37 min** | Filtered strictly to `ride_status = 'completed'` |

---

## 2. Service Category Performance & Passenger vs Parcel Split

| Service | Service Line | Total Bookings | Share | Completed | Cancelled | Canc. Rate | Completed Gross Fare (INR) | Gross Fare Share | Avg Fare (INR) | Median Fare (INR) | Avg Dist (km) | Avg Dur (min) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `bike` | Passenger Mobility | 15,128 | 30.26% | 13,567 | 1,561 | 10.32% | 7,432,783.95 | 30.20% | 547.86 | 542.43 | 25.35 | 64.04 |
| `auto` | Passenger Mobility | 12,327 | 24.65% | 11,114 | 1,213 | 9.84% | 6,099,731.32 | 24.78% | 548.83 | 549.96 | 25.53 | 65.04 |
| `cab economy` | Passenger Mobility | 10,202 | 20.40% | 9,148 | 1,054 | 10.33% | 5,006,233.04 | 20.34% | 547.25 | 545.35 | 25.50 | 64.18 |
| `parcel` | Parcel Logistics | 7,459 | 14.92% | 6,747 | 712 | 9.55% | 3,686,514.15 | 14.98% | 546.39 | 543.79 | 25.65 | 64.42 |
| `bike lite` | Passenger Mobility | 4,884 | 9.77% | 4,388 | 496 | 10.16% | 2,387,720.59 | 9.70% | 544.15 | 540.37 | 25.65 | 63.97 |
| **Passenger Mobility Subtotal** | **4 Services** | **42,541** | **85.08%** | **38,217** | **4,324** | **10.16%** | **20,926,468.90** | **85.02%** | **547.57** | **545.16** | **25.48** | **64.36** |
| **Parcel Logistics Subtotal** | **1 Service** | **7,459** | **14.92%** | **6,747** | **712** | **9.55%** | **3,686,514.15** | **14.98%** | **546.39** | **543.79** | **25.65** | **64.42** |

**Key Insights**:
- Volume and gross booking share mirror the synthetic generator weights (`30/25/20/15/10%`).
- Average completed fare (`INR 544.15–548.83`), cancellation rate (`9.55%–10.33%`), distance (`25.35–25.65 km`), and duration (`63.97–65.04 min`) are statistically invariant across all 5 categories (confirmed by Kruskal-Wallis `p = 0.906` for fare and Chi-Square `p = 0.306` for cancellations).
- Despite numerical parity, **Parcel Logistics (`INR 3.69M`, `14.98%`)** must remain segregated from **Passenger Mobility (`INR 20.93M`, `85.02%`)** in downstream warehouse and BI models.

![Service Volume and Gross Completed Booking Value](charts/01_service_volume_and_gross_fare.png)

---

## 3. Gross Fare Structure & Outlier Analysis

- **Fare Band Distribution**: Completed fares are spread evenly from `INR 50.58` to `INR 1,048.80`: `50–200` (`6,022` / `13.39%`), `200.01–400` (`9,567` / `21.28%`), `400.01–600` (`9,380` / `20.86%`), `600.01–800` (`9,431` / `20.97%`), and `800.01–1,050` (`10,564` / `23.49%`).
- **Univariate vs Ratio Outliers**: Because `ride_charge ~ U(50, 1000)` and `misc_charge ~ U(0, 50)`, univariate `total_fare` has **`0` IQR outliers** and **`0` Z-score outliers** (`excess_kurtosis = -1.20`). However, decoupling from `distance` causes severe derived `fare_per_km` ratio outliers: **`4,988` IQR outliers (`11.09%`)**, with **`4,164` rides (`9.26%`) > INR 100/km** (up to `INR 995.80/km`) and **`3,051` rides (`6.79%`) <= INR 5/km** (`3,050` strictly `< 5/km`).
- **Three-Way Financial Reconciliation**: Source CSV raw decimals, Python integer-paise sums, `ride_charge + misc_charge`, service rollups, payment rollups, and monthly rollups all reconcile to **`INR 24,612,983.05`** with **`0` paise variance**.

![Fare Bands and Implied Fare-per-km Outlier Tails](charts/02_fare_distribution_and_components.png)

---

## 4. Temporal Analysis (Complete vs Partial Months & Normalized DOW)

| Year-Month | Status | Observed / Calendar Days | Total Bookings | Avg Bookings / Active Day | Completed Gross Fare (INR) | Avg Gross Fare / Active Day (INR) |
|---|---|---:|---:|---:|---:|---:|
| `2024-06` | **Partial Month** | 14 / 30 (46.67%) | 11,277 | 805.50 | 5,548,695.60 | 396,335.40 |
| `2024-07` | **Complete Month** | 31 / 31 (100.00%) | 25,552 | 824.26 | 12,516,755.80 | 403,766.32 |
| `2024-08` | **Partial Month** | 16 / 31 (51.61%) | 13,171 | 823.19 | 6,547,531.65 | 409,220.73 |

- **Weekday vs Weekend Normalization**: Across the 61-day window (`Mon 2024-06-17` to `Fri 2024-08-16`), Mon–Fri each occur **9 times** (`45` total weekdays) while Sat–Sun each occur **8 times** (`16` total weekend days). Raw totals falsely display an `-11.1%` weekend dip (`6,540–6,584` vs `7,327–7,432`); normalized daily rates are identical (**`819.47/day` weekdays vs `820.25/day` weekends**, Welch `t = -0.0905, p = 0.9287`).
- **Service-Specific Hourly Profile**: Across all 24 hours and all 5 services, hourly shares hover narrowly around the `4.17%/hr` uniform expectation (`chi2 = 23.10, p = 0.455`). No morning/evening rush hour exists.

![Monthly and Day-of-Week Normalization](charts/03_temporal_monthly_and_dow_normalization.png)

![Service-Specific Hourly Share Heatmap](charts/04_service_hourly_heatmap.png)

---

## 5. Location Analysis (Derived Base Localities — Zero Fabricated Coordinates)

- Stripping the `88` synthetic suffixes from `13,364` raw strings cleanly recovers **`152` derived base Bangalore localities** (`0` unparsed rows). `12,304` pickup rows (`24.61%`) carry overtly fictional non-Bangalore suffixes (`Harbor`, `Pier`, `Quay`, `Cove`, `Dam`, `Mews`, `Cutting`, etc.).
- **Critical Forensic Discovery — Top-7 Duplicate Generator Entry Artifact**:
  - Exactly **7 derived base localities** have **~2× the volume** (`612–653` pickups; `1,239–1,313` combined touchpoints) of the other `145` localities (`315–369` pickups):
    1. `Kothanur` (`653` pickups / `620` drops)
    2. `Ramamurthy Nagar` (`645` pickups / `668` drops)
    3. `Banaswadi` (`639` pickups / `629` drops)
    4. `Kalyan Nagar` (`631` pickups / `634` drops)
    5. `HRBR Layout` (`629` pickups / `610` drops)
    6. `Hulimavu` (`620` pickups / `675` drops)
    7. `Gottigere` (`612` pickups / `648` drops)
  - All other `145` localities sit tightly around `~314.5` bookings (`50,000 / 159` slots = `314.5`), proving those 7 area names were accidentally **duplicated in the synthetic generator's locality array** (`152 + 7 = 159` entries). Consequently, the top derived OD corridors (`Kothanur -> Gottigere`, `Hulimavu -> Gottigere`, `Ramamurthy Nagar -> Gottigere`) are `2×2 = 4×` probability artifacts — NOT genuine Bangalore commute corridors (their recorded distances still span `1.6–49.8 km`, range `43–48 km`).
  - Minor spelling variants (`Kothnur` vs `Kothanur`, `Banerghatta Road`) also persist in the base list. No coordinates exist and none were fabricated.

![Top 15 Derived Base Bangalore Localities](charts/05_top_derived_base_localities.png)

---

## 6. Operational Telemetry & Payment Channels

- **Operational Anomalies (All Retained via Boolean Flags)**:
  - Implied speeds `> 60 km/h`: **`7,559` rides (`15.12%` of all; `6,777` / `15.07%` of completed)**, including **`3,293` rides (`6.59%`) > `100 km/h`** (max `299.82 km/h`).
  - Implied speeds `< 3 km/h`: **`2,297` rides (`4.59%` strict `<3`; `2,303` / `4.61%` `<=3`)**.
  - Total implausible speed (`<3` or `>60 km/h`): **`9,856` rides (`19.71%`)**.
  - Cancelled telemetry contradiction: **`5,036 / 5,036` (`100.0%`)** of cancelled bookings retain `1–50 km` distance and `10–119 min` duration.
  - Self-loops: **`4`** exact raw `source == destination` trips (`25.04–46.92 km`) and **`340`** intra-base-locality trips (`0.68%`).
- **Payment Channels**:
  - Completed rides split uniformly across 4 digital rails: `Paytm` (`11,315` / `25.16%`, `INR 6.20M`), `GPay` (`11,268` / `25.06%`, `INR 6.17M`), `Amazon Pay` (`11,225` / `24.96%`, `INR 6.13M`), and `QR scan` (`11,156` / `24.81%`, `INR 6.11M`).
  - All `5,036` cancelled rows stored literal `"nan"`, normalized non-destructively to **`Not Applicable (Cancelled)`**.
  - **Absent Real-World Channels**: `Cash`, `Credit Card`, `Debit Card`, and `Rapido Wallet` all have **`0` records** in the source and are explicitly disclosed rather than invented.

![Operational Speed Bands and Payment Mix by Service](charts/06_operational_speed_and_payment_mix.png)
