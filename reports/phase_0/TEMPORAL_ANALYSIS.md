# Temporal Analysis & Validation — RapidoPulse Phase 0

Machine-readable outputs:
- Daily ride counts: [`artifacts/temporal_daily_volume.csv`](artifacts/temporal_daily_volume.csv)
- Hourly distribution: [`artifacts/temporal_hourly_distribution.csv`](artifacts/temporal_hourly_distribution.csv)
- Full JSON metrics: [`artifacts/phase0_primary_audit.json`](artifacts/phase0_primary_audit.json)

## 1. Date & Timestamp Coverage Summary

| Metric | Verified Value |
|---|---|
| **Earliest Date / Timestamp** | `2024-06-17` (`2024-06-17 00:00:55.769574`) |
| **Latest Date / Timestamp** | `2024-08-16` (`2024-08-16 23:59:24.658424`) |
| **Inclusive Calendar Span** | **61 days** (60 days prior to `2024-08-16` plus boundary day `2024-08-16`) |
| **Distinct Dates Observed** | **61** |
| **Missing Calendar Dates** | **0** (continuous daily coverage) |
| **Invalid Dates / Impossible Timestamps** | **0** / **0** (`0` dates after Kaggle upload timestamp `2024-08-16`) |
| **Timezone Metadata** | Unspecified in file (assumed IST / `Asia/Kolkata`) |

## 2. Calendar Month Completeness (Partial vs Full Months)

| Year-Month | First Observed Date | Last Observed Date | Observed Days | Calendar Days in Month | Complete Month? | Ride Count |
|---|---|---|---:|---:|---|---:|
| `2024-06` | `2024-06-17` | `2024-06-30` | 14 | 30 | **No (Partial: 46.7%)** | 11,277 |
| `2024-07` | `2024-07-01` | `2024-07-31` | 31 | 31 | **Yes (Full: 100.0%)** | 25,552 |
| `2024-08` | `2024-08-01` | `2024-08-16` | 16 | 31 | **No (Partial: 51.6%)** | 13,171 |

**Governance Rule for Phase 1+ BI**: Naive month-over-month (MoM) total volume charts comparing June (`11,277`), July (`25,552`), and August (`13,171`) will fabricate a fake "+126% July surge / -48% August crash" purely due to partial boundary months. Any monthly comparison MUST normalize to **average rides per active day** (`805.5/day` in June, `824.3/day` in July, `823.2/day` in August) or restrict full-month reporting to July 2024.

## 3. Daily Volume & Uniformity Audit

- **Daily Ride Volume**: Min `753` (`2024-06-17`), Max `888` (`2024-08-03`), Mean `819.67`, Std Dev `25.63`, Coefficient of Variation (CV) **`3.13%`**.
- **Chi-Square Uniformity Test across 61 Days**: `chi2 = 48.0795`, `df = 60`, **`p = 0.8661`** — daily counts are statistically indistinguishable from pure uniform random date assignment (`p > 0.05`, no growth trend, no holiday dips, no monsoon weather spikes).
- **Service Mix Stability Across Months**: Monthly share of `bike` (`29.82%–30.84%`), `auto` (`23.95%–25.02%`), `cab economy` (`20.32%–20.46%`), `parcel` (`14.56%–15.32%`), and `bike lite` (`9.42%–10.05%`) shows zero directional drift.

## 4. Day-of-Week Audit (and the Calendar-Occurrence Trap)

| Day of Week | Calendar Occurrences in Window | Total Rides | Share of All Rides (%) | Avg Rides per Calendar Occurrence |
|---|---:|---:|---:|---:|
| Monday | 9 | 7,432 | 14.864% | 825.78 |
| Tuesday | 9 | 7,384 | 14.768% | 820.44 |
| Wednesday | 9 | 7,327 | 14.654% | 814.11 |
| Thursday | 9 | 7,404 | 14.808% | 822.67 |
| Friday | 9 | 7,329 | 14.658% | 814.33 |
| Saturday | 8 | 6,584 | 13.168% | 823.00 |
| Sunday | 8 | 6,540 | 13.080% | 817.50 |

- **Weekday Avg/Day**: `819.47` rides/day
- **Weekend Avg/Day**: `820.25` rides/day
- **Weekday-to-Weekend Ratio**: **`0.9990`** (virtually identical)
- **Critical Reporting Trap**: Because the 61-day window starts on Monday (`2024-06-17`) and ends on Friday (`2024-08-16`), weekdays occur **9 times** each while Saturdays and Sundays occur **8 times** each. Plotting raw total rides by day of week creates an artificial **-11.1% weekend drop** that completely disappears once normalized per calendar occurrence.

## 5. Hourly Distribution & Microsecond Forensic Findings

- **Hourly Range**: Min `2,000` rides (`02:00`, `4.00%`) to Max `2,185` rides (`09:00`, `4.37%`), against a flat uniform expectation of `2,083.33` rides/hour (`4.167%`).
- **Chi-Square Uniformity Test across 24 Hours**: `chi2 = 23.0963`, `df = 23`, **`p = 0.4552`** — fails to reject flat uniformity.
- **Commute vs Overnight Ratio**: Peak commute hours (`08–10` and `17–20`) average `2,107.57` rides/hour vs overnight (`01–04`) averaging `2,063.25` rides/hour (ratio = **`1.0215`**). Real Bangalore ride-hailing typically shows a `5x–12x` peak-to-overnight ratio.
- **Microsecond Generation Artifact**: All `50,000` rows carry 6-digit fractional seconds, yet collapse into only **49 distinct microsecond values** spaced by ~`15.6 ms` (Windows system timer resolution `1/64 s`), with ~`2,800–3,022` rows per tick.

![Temporal Uniformity Audit: Daily and Hourly Distributions](charts/02_temporal_uniformity_audit.png)

## 6. Trend & Seasonality Feasibility Verdict

- **Short-Window Structural Time Slicing**: **Supported with limitations** (date dimension, rolling 7-day averages, day-part buckets can be engineered accurately in PostgreSQL/DAX).
- **Trend Forecasting, Seasonality, or Annual Demand Claims**: **Strictly Prohibited / Unsupported**. Only 61 days (1 complete calendar month + 2 partial months) exist, and both daily and hourly demand are statistically flat (`p = 0.866` and `p = 0.455`). No seasonal, annual, festive, or rush-hour business claims may be made from this source.
