# Data Dictionary — Primary Dataset (`rides_data.csv`)

Machine-readable schema profile: [`artifacts/schema_profile.csv`](artifacts/schema_profile.csv)  
Full JSON audit: [`artifacts/phase0_primary_audit.json`](artifacts/phase0_primary_audit.json)

## 1. Table-Level Overview

- **File**: `data/raw/primary/rides_data.csv`
- **Grain**: One row per ride/parcel booking event (`50,000` rows, `13` columns)
- **Verified Primary Key**: `ride_id` (`50,000` distinct non-null values, `100.0%` match regex `^RD\d{16}$`, `0` duplicates)
- **Foreign Keys / Dimension Candidates**: `services` (5), `ride_status` (2), `payment_method` (4 + null), `source` (12,982), `destination` (12,977), `date` (61)
- **Missing Entity Identifiers**: No `customer_id`, no `driver_id` / `captain_id`, no `vehicle_id`, no `city_id` or geographic coordinates.

## 2. Column-by-Column Dictionary

| # | Column Name | Raw CSV Format | Pandas Inferred Dtype | Recommended PostgreSQL Target Type (Phase 1+) | Semantic Role | Null Count (%) | Distinct Non-Null | Observed Range / Allowed Values | Unit / Currency Assumption | Ambiguity & Governance Notes |
|---:|---|---|---|---|---|---:|---:|---|---|---|
| 1 | `services` | String | `str` | `VARCHAR(32) NOT NULL` | Categorical (Dim) | 0 (0.00%) | 5 | `bike` (15,128), `auto` (12,327), `cab economy` (10,202), `parcel` (7,459), `bike lite` (4,884) | Service category label | Mixes passenger ride-hailing with `parcel` logistics; no pricing differentiation observed across tiers. |
| 2 | `date` | `YYYY-MM-DD` | `str` | `DATE NOT NULL` | Date (Dim) | 0 (0.00%) | 61 | `2024-06-17` to `2024-08-16` | ISO-8601 calendar date | Timezone not specified; assumed IST (`Asia/Kolkata`) based on Bangalore context. |
| 3 | `time` | `HH:MM:SS.ffffff` | `str` | `TIME(0) NOT NULL` (retain raw in staging) | Time (Dim) | 0 (0.00%) | 49,363 | `00:00:55.769574` to `23:59:24.658424` | Local time of day | Kaggle card specifies `HH:MM:SS`, but raw file stores 6-digit microseconds clustered into 49 Windows timer ticks. |
| 4 | `ride_status` | String | `str` | `VARCHAR(16) NOT NULL` | Categorical (Dim) | 0 (0.00%) | 2 | `completed` (44,964 / 89.93%), `cancelled` (5,036 / 10.07%) | Booking outcome | Binary only; does not distinguish customer cancellation, driver cancellation, or no-driver-found. |
| 5 | `source` | Free text | `str` | `VARCHAR(128) NOT NULL` | High-Card Text (Dim) | 0 (0.00%) | 12,982 | e.g., `Kothanur Landing`, `Basavanagudi 3rd Block` | Location label (no coords) | Synthetic combination of 152 Bangalore localities × 88 suffixes including non-real suffixes (`Harbor`, `Cove`, `Dam`). |
| 6 | `destination` | Free text | `str` | `VARCHAR(128) NOT NULL` | High-Card Text (Dim) | 0 (0.00%) | 12,977 | e.g., `Gottigere Landing`, `Bikasipura 1st Stage` | Location label (no coords) | Same synthetic generator as `source`; 12,595 shared values with `source`; 4 self-loop rows (`source == destination`). |
| 7 | `duration` | Integer string | `int64` | `SMALLINT NOT NULL` | Numeric Discrete | 0 (0.00%) | 110 | Min `10`, Median `64`, Mean `64.32`, Max `119` (note: max is 119, not 120) | Minutes (assumed from card) | Populated for all 5,036 cancelled rides; statistically independent of `distance` (`r = 0.0089`). |
| 8 | `ride_id` | `RD` + 16 digits | `str` | `CHAR(18) PRIMARY KEY` | Primary Key | 0 (0.00%) | 50,000 | `^RD\d{16}$` (100% compliant) | Surrogate ride ID | Unique across all 50,000 rows; no embedded timestamp or sequence structure. |
| 9 | `distance` | Decimal string (≤2dp) | `float64` | `NUMERIC(6,2) NOT NULL` | Numeric Continuous | 0 (0.00%) | 4,901 | Min `1.00`, Median `25.46`, Mean `25.53`, Max `50.00` | Kilometers (assumed from card) | Populated for all 5,036 cancelled rides; independent of OD pair, `duration`, and `total_fare`. |
| 10 | `ride_charge` | Decimal string or `""` | `float64` | `NUMERIC(10,2) NULL` | Numeric Continuous | 5,036 (10.07%) | 35,870 | Min `50.03`, Median `520.03`, Mean `522.43`, Max `999.96` | INR (assumed; unencoded) | Empty string `""` on 100% of cancelled rides; 0% missing on completed rides; uniform `U(50, 1000)`. |
| 11 | `misc_charge` | Decimal string or `""` | `float64` | `NUMERIC(10,2) NULL` | Numeric Continuous | 5,036 (10.07%) | 5,001 | Min `0.00`, Median `25.07`, Mean `24.96`, Max `50.00` | INR (assumed; unencoded) | Empty string `""` on cancelled rides; 8 completed rides have `0.00`; uniform `U(0, 50)` regardless of service. |
| 12 | `total_fare` | Decimal string or `""` | `float64` | `NUMERIC(10,2) NULL` | Numeric Continuous | 5,036 (10.07%) | 37,414 | Min `50.58`, Median `544.92`, Mean `547.39`, Max `1,048.80` | INR (assumed; unencoded) | Exact sum `ride_charge + misc_charge` (within `2.27e-13`); 10,671 rows exhibit IEEE 754 float drift (`>2` decimals). Gross fare, **NOT** Rapido net revenue. |
| 13 | `payment_method` | String or literal `"nan"` | `str` | `VARCHAR(32) NULL` | Categorical (Dim) | 5,036 (10.07%) | 4 | `Paytm` (11,315), `GPay` (11,268), `Amazon Pay` (11,225), `QR scan` (11,156) | Payment rail | Encoded as literal `"nan"` on all 5,036 cancelled rows; omits Cash, Credit/Debit Card, and Wallet. |

## 3. Notable Discrepancies Between Published Card and Observed Schema

1. **`duration` Upper Bound**: Published card states `10 to 120 minutes`, whereas the actual observed range is `10 to 119 minutes` (`110` distinct integers, consistent with Python `random.randint(10, 119)` or `np.random.randint(10, 120)` where upper bound is exclusive).
2. **`time` Precision**: Published card states `HH:MM:SS`, whereas raw CSV contains `HH:MM:SS.ffffff`.
3. **Null Representation Asymmetry**: Cancelled rides encode missing numeric fares as empty strings (`""`), whereas `payment_method` encodes missingness as the literal text string `"nan"`.
4. **Unit & Currency Omission**: Neither kilometers, minutes, timezone, nor INR currency are encoded in column headers or metadata columns; all units are assumed from the Kaggle description and Bangalore context.
