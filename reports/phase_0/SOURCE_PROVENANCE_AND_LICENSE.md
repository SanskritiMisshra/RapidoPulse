# Source Provenance, Authenticity & License Audit — RapidoPulse Phase 0

## 1. Primary Dataset Provenance

| Metadata Field | Verified Value (Kaggle API v1) |
|---|---|
| **Title** | Bangalore Rapido Ride Services Dataset |
| **Subtitle** | A Comprehensive Analysis of Ride Services in Bangalore |
| **Kaggle Identifier** | `vishaldeoprasad/bangalore-rapido-ride-services-dataset` (Dataset ID `5550713`) |
| **Canonical URL** | https://www.kaggle.com/datasets/vishaldeoprasad/bangalore-rapido-ride-services-dataset |
| **Creator / Owner** | Vishal Deo Prasad (`vishaldeoprasad`) |
| **Version** | Version 1 (`Initial release`), published `2024-08-16T05:19:10.673Z` |
| **License** | **MIT License** (`licenseName: "MIT"`) |
| **Attribution Requirement** | Under the MIT License, derivative works and redistributions must retain the copyright notice (Vishal Deo Prasad) and the MIT permission/disclaimer notice. |
| **Acquisition Method** | Official `kagglehub` library using locally configured Kaggle credentials (`~/.kaggle/access_token`); no credentials committed or shared. |
| **Raw Metadata Snapshot** | [`artifacts/kaggle_primary_metadata.json`](artifacts/kaggle_primary_metadata.json) |

### 1.1 Authenticity Verdict: Synthetic / Simulated Dataset

**The primary dataset is NOT official Rapido production data.** Both the Kaggle data card and five independent forensic findings from `rides_data.csv` prove it was programmatically generated in Python on `2024-08-16`:

1. **Windows Timer-Tick Microsecond Clustering**: All 50,000 rows carry fractional seconds in `time` (`HH:MM:SS.ffffff`), yet all 50,000 rows collapse into only **49 distinct microsecond values** spaced by ~15.6 ms (standard Windows system clock tick `1/64 s = 15,625 µs`), with ~2,800–3,000 rows per tick (e.g., `.658424` appears 3,022 times, `.611537` appears 2,962 times). This proves a batch Python loop executed in under 1 second calling `datetime.now()`.
2. **Exact Synthetic Parameter Distributions**: Observed service weights (`bike` 30.26%, `auto` 24.65%, `cab economy` 20.40%, `parcel` 14.92%, `bike lite` 9.77%) and completion rate (`89.93%` completed / `10.07%` cancelled) match the data card's declared fixed random sampling weights (30/25/20/15/10% and 90/10%).
3. **Complete Statistical Independence Between Core Economic & Physical Variables**:
   - `total_fare` vs `distance`: Pearson `r = -0.004726` (Spearman `rho = -0.004830`)
   - `total_fare` vs `duration`: Pearson `r = -0.013001`
   - `distance` vs `duration`: Pearson `r = +0.008928`
   - `misc_charge` vs `ride_charge`: Pearson `r = -0.000794`
   - Mean `total_fare` is statistically identical across all 5 service categories (`544.15` to `548.83`), including `bike lite` vs `cab economy` vs `parcel`.
4. **Uniform Temporal Generation**: Daily ride counts (`chi2 = 48.08, df = 60, p = 0.866`) and hourly ride counts (`chi2 = 23.10, df = 23, p = 0.455`) are statistically indistinguishable from flat discrete uniform distributions; commute hours average `2,107.6` rides/hr vs overnight `01:00–04:00` averaging `2,063.3` rides/hr (ratio `1.0215`).
5. **Cartesian-Product Synthetic Location Names**: The `13,364` distinct locations are drawn from an exact `152 base Bangalore localities × 88 suffixes` product, pairing landlocked Bangalore areas with fictional coastal/UK suffixes (`Balagere Harbor`, `Babusapalya Cove`, `Nagawara Dam`, `Mahadevapura Mews`, `Hulimavu Cutting`, `Frazer Town Works`).

### 1.2 Governance & Licensing Position for RapidoPulse

- **Permitted Use**: MIT permits educational, portfolio, analytical engineering, SQL warehouse modeling, statistical auditing, and BI platform development with proper attribution.
- **Redistribution Control**: Even though MIT permits redistribution, `data/raw/` remains gitignored per Phase 0 governance rules unless explicit project-owner approval is given.
- **Mandatory Disclosure**: Every downstream dashboard, SQL doc, and executive summary in RapidoPulse must explicitly state that the dataset is a **synthetic Bangalore Rapido-themed ride-services dataset** and must never be represented as official Rapido operational or financial records.

## 2. Secondary Reference Dataset Provenance

| Metadata Field | Verified Value (GitHub REST API) |
|---|---|
| **Repository** | `AayushSingh098/Rapido-Ride-Booking-Analysis` |
| **Canonical URL** | https://github.com/AayushSingh098/Rapido-Ride-Booking-Analysis |
| **Owner** | `AayushSingh098` (GitHub user ID `178026329`) |
| **Created / Last Pushed** | `2026-08-22T16:20:09Z` / `2026-08-22T16:25:29Z` |
| **License** | **None (`license: null`)** — default copyright ("All Rights Reserved") applies; no open-source license file exists in the repository. |
| **Raw Metadata Snapshot** | [`artifacts/github_secondary_metadata.json`](artifacts/github_secondary_metadata.json) |
| **Authenticity Assessment** | **Also synthetic and brand-mismatched**: Contains Ola's exact 7-tier vehicle taxonomy (`Mini`, `Prime Sedan`, `Prime Plus`, `Prime SUV`, `Auto`, `Bike`, `eBike`) rebranded under a Rapido repository title, has zero fare-distance correlation (`r = 0.000299`), and carries `31,823` blank trailing Excel rows (only `71,201` populated rows despite README claiming `100,000+`). |

## 3. Summary Provenance Comparison

- **Primary (Kaggle)**: Clear MIT license, reproducible versioned download, exact Rapido-aligned service categories (`bike`, `bike lite`, `auto`, `cab economy`, `parcel`), 61-day window, zero missing license risk.
- **Secondary (GitHub)**: **No license** (`null`), Ola-branded vehicle tiers mislabeled as Rapido, 31-day single-month window, README row-count overstatement (`100,000+` claimed vs `71,201` actual non-empty rows).
