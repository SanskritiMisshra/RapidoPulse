# Geographic Feasibility Audit — RapidoPulse Phase 0

Full JSON metrics: [`artifacts/phase0_primary_audit.json`](artifacts/phase0_primary_audit.json)

## 1. Location Cardinality & Naming Consistency

| Geographic Audit Metric | Verified Value |
|---|---:|
| **Distinct Pickup Locations (`source`)** | `12,982` |
| **Distinct Drop Locations (`destination`)** | `12,977` |
| **Total Distinct Location Labels (Union)** | `13,364` |
| **Shared Labels (appearing as both pickup & drop)** | `12,595` (`94.25%` of union) |
| **Pickup-Only / Drop-Only Labels** | `387` / `382` |
| **Casing Collisions (`source` / `destination`)** | `0` / `0` |
| **Leading/Trailing Whitespace Issues** | `0` / `0` |
| **Pickup Frequency per Location** | Min `1`, Median `4.0`, Mean `3.85`, Max `23` (`Kothanur Landing`) |
| **Drop Frequency per Location** | Min `1`, Median `4.0`, Mean `3.85`, Max `23` (`Gottigere Landing`) |
| **Coordinate Columns Present (`lat`/`lon`/`geohash`)** | **0 (`None`)** |

## 2. Structural Anatomy of Synthetic Location Names

Forensic token analysis proves the location vocabulary was programmatically generated as a **Cartesian product of `152` Bangalore base localities × `88` suffixes** (`76` generic English street/place nouns + `6` Stages [`1st–6th Stage`] + `6` Blocks [`1st–6th Block`] = `13,376` possible strings; `13,364` observed = `99.91%` coverage).

Crucially, dozens of suffixes are **geographically fictional for landlocked Bengaluru** (elevation ~920 m):

| Fictional / Non-Bangalore Suffix | Distinct Locations Generated | Pickup (`source`) Rows | Drop (`destination`) Rows | Example Values |
|---|---:|---:|---:|---|
| `Harbor` | 152 | 624 | 560 | `Balagere Harbor` |
| `Pass` | 152 | 604 | 565 | `Subramanyapura Pass` |
| `Cove` | 152 | 576 | 555 | `Babusapalya Cove`, `Ganganagar Cove` |
| `Mews` | 152 | 573 | 545 | `Mahadevapura Mews`, `Hosur Road Mews` |
| `Works` | 152 | 569 | 485 | `Frazer Town Works` |
| `Ridge` | 152 | 557 | 547 | `Hebbal Kempapura Ridge` |
| `Cutting` | 152 | 548 | 539 | `Hulimavu Cutting`, `HRBR Layout Cutting` |
| `Cut` | 152 | 543 | 544 | `Whitefield Cut`, `Jayanagar Cut` |
| `Dam` | 152 | 543 | 550 | `Nagawara Dam` |
| `Valley` | 152 | 541 | 570 | `HRBR Layout Valley` |
| `Pointe` | 152 | 524 | 549 | `Dooravani Nagar Pointe` |
| `Arc` | 151 | 519 | 542 | `Kanakapura Arc` |

## 3. Origin–Destination (OD) Sparsity & Distance Contradictions

| OD Matrix Metric | Verified Value |
|---|---:|
| **Theoretical OD Pairs (`12,982 × 12,977`)** | `168,467,414` |
| **Distinct Observed OD Routes (`source -> destination`)** | **`49,993`** out of `50,000` rides |
| **Routes Appearing Exactly Once** | **`49,986` (`99.99%` of routes)** |
| **Routes Appearing 2+ Times** | **`7`** (maximum frequency on any single route = **`2`**) |
| **Same Origin & Destination (`source == destination`)** | **`4` rides (`0.008%`)** |
| **Distance on Self-Loop Trips (`source == destination`)** | Min `25.04 km`, Median `32.18 km`, Mean `34.08 km`, Max `46.92 km` |

### Repeat-Route Distance Consistency Test

Across the `7` OD pairs that appear twice, recorded trip distances diverge wildly — proving `distance` was sampled independently of `source` and `destination`:

| Repeated OD Route (`source -> destination`) | Rides | Ride 1 Distance (km) | Ride 2 Distance (km) | Range Difference (km) |
|---|---:|---:|---:|---:|
| `Anekal Woods -> Yelahanka Complex` | 2 | 8.51 | 49.94 | **41.43** |
| `Jayanagar Cut -> Yelahanka Landing` | 2 | 5.92 | 41.33 | **35.41** |
| `Kundalahalli 6th Stage -> Gottigere 5th Stage` | 2 | 17.15 | 49.12 | **31.97** |
| `Naganathapura Close -> Koramangala 7th Block Vista` | 2 | 5.57 | 23.65 | **18.08** |
| `Magadi Road 5th Stage -> Rachenahalli Landing` | 2 | 17.88 | 35.22 | **17.34** |

Mean within-route distance range across repeated pairs is **`22.75 km`** (`std = 16.09 km`).

## 4. Coordinate Availability & Geocoding Assessment

1. **No coordinates exist** in `rides_data.csv` (neither pickup nor drop latitude/longitude).
2. **Direct geocoding of raw `source`/`destination` strings is NOT feasible**: Strings such as `Balagere Harbor`, `Nagawara Dam`, or `Whitefield Cut` do not exist on OpenStreetMap or Google Maps and would produce high failure rates or false matches outside Bengaluru.
3. **Never fabricate coordinates**: Phase 0 governance strictly prohibits inventing lat/lon values.
4. **Feasible Phase 1 Path (if spatial visuals are desired later)**:
   - Strip the synthetic suffix deterministically in the staging layer to recover the **152 base Bangalore localities** (e.g., `Koramangala`, `Whitefield`, `HSR Layout`, `Indiranagar`, `Electronic City`) into a `base_locality_name` attribute (~`329` rides per base locality).
   - Keep `dim_location` strictly text-based in Phase 1 unless the project owner explicitly approves joining an external, auditable Bengaluru locality centroid table (e.g., OpenStreetMap/Nominatim verified BBMP ward/locality coordinates) strictly at the `base_locality_name` grain, clearly disclosed as approximate locality centroids rather than actual GPS pickup pins.

## 5. Geographic Feasibility Verdict

- **Exact GPS / Hotspot / Spatial Density Mapping**: **Unsupported**.
- **Raw OD Corridor Ranking**: **Severely limited** (`99.99%` single-occurrence routes; max count = `2`).
- **Derived Base-Locality Aggregation (152 Bangalore Areas)**: **Feasible in Phase 1 with limitations** (non-spatial bar/matrix rankings only; spatial map visuals require an approved external locality reference table and must disclose uniform synthetic distribution).
