# RapidoPulse — Phase 4: Power Query (M) & PostgreSQL Connector Documentation

**Project**: RapidoPulse — Mobility Intelligence & Operations Analytics Platform  
**Connector**: Native Power BI `PostgreSQL.Database` connector (Import Mode)  
**Target Schema**: `analytics` only (`rapidopulse` database on PostgreSQL `17.12`)  
**Authentication Role**: `rapidopulse_bi_ro` (least-privilege read-only BI role — zero write access, zero access to `raw`, `staging`, or `audit`)

---

## 1. Connection Parameters (`expressions.tmdl`)

All Power Query partitions reference three shared Power Query parameters defined in `powerbi/RapidoPulse.SemanticModel/definition/expressions.tmdl`. **Zero passwords or credentials exist anywhere in the PBIP repository.**

```powerquery
expression PgHost = "localhost" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]
expression PgPort = "5432" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]
expression PgDatabase = "rapidopulse" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]
```

### Configuring `rapidopulse_bi_ro` Credentials in Power BI Desktop

1. Ensure the local PostgreSQL `17.12` `rapidopulse` instance is running (`python -m rapidopulse.db.provision` or `pg_ctl start`).
2. Open `powerbi/RapidoPulse.pbip` in **Power BI Desktop** (March 2024 or later with PBIP/TMDL/PBIR support enabled under *Preview Features* if required).
3. If prompted for PostgreSQL database credentials:
   - Choose **Database** authentication.
   - **User name**: `rapidopulse_bi_ro`
   - **Password**: value of `RP_BI_RO_PASSWORD` from the local gitignored `.env` file.
   - **Privacy Level**: `Organizational` (or `Private` for local single-host development).
4. Credentials are stored exclusively in Power BI Desktop's encrypted local Windows credential store — never serialized into `powerbi/` files.

---

## 2. Partition M Queries (7 Imported Star-Schema Tables)

Only the `7` core analytical star-schema tables are imported into the VertiPaq in-memory model; the `10` PostgreSQL `analytics.vw_*` views serve as independent SQL validation references and direct-query verification surfaces rather than redundant model tables (preventing model bloat and duplicate aggregation paths).

| Semantic Model Table | PostgreSQL Source Object | Row Count | Import Policy |
|---|---|---:|---|
| `dim_date` | `analytics.dim_date` | `61` | Full table import (`15` columns) |
| `dim_time` | `analytics.dim_time` | `1,440` | Full table import (`7` columns) |
| `dim_service` | `analytics.dim_service` | `5` | Full table import (`5` columns) |
| `dim_ride_status` | `analytics.dim_ride_status` | `2` | Full table import (`5` columns) |
| `dim_payment_method` | `analytics.dim_payment_method` | `5` | Full table import (`4` columns) |
| `dim_location` | `analytics.dim_location` | `13,364` | Full table import (`7` columns) |
| `fact_rides` | `analytics.fact_rides` | `50,000` | Explicit `Table.SelectColumns` (`33` columns; omits audit ETL metadata) |

### Dimension Partition Template (`dim_date`, `dim_time`, `dim_service`, `dim_ride_status`, `dim_payment_method`, `dim_location`)

```powerquery
let
    Source = PostgreSQL.Database(PgHost & ":" & PgPort, PgDatabase),
    analytics_dim_date = Source{[Schema="analytics",Item="dim_date"]}[Data]
in
    analytics_dim_date
```

### Fact Partition (`fact_rides`) — Explicit Column Pruning for Query Folding

```powerquery
let
    Source = PostgreSQL.Database(PgHost & ":" & PgPort, PgDatabase),
    analytics_fact_rides = Source{[Schema="analytics",Item="fact_rides"]}[Data],
    SelectedColumns = Table.SelectColumns(
        analytics_fact_rides,
        {
            "ride_id", "date_key", "time_key", "service_key", "status_key",
            "payment_method_key", "pickup_location_key", "drop_location_key",
            "distance_km", "duration_min", "implied_speed_kmh", "fare_per_km_inr",
            "base_ride_charge_inr", "misc_charge_inr", "total_recorded_fare_inr",
            "base_ride_charge_paise", "misc_charge_paise", "total_fare_paise",
            "is_completed", "is_cancelled", "is_parcel_service",
            "is_speed_implausible", "is_speed_gt_60_kmh", "is_speed_extreme_gt_100_kmh",
            "is_speed_low_lt_3_kmh", "is_self_loop_raw", "is_self_loop_base_locality",
            "is_cancelled_with_telemetry", "is_payment_literal_nan",
            "has_total_fare_float_drift", "is_synthetic_suffix_source",
            "is_synthetic_suffix_destination", "is_fare_per_km_extreme"
        }
    ),
    TypedMoney = Table.TransformColumnTypes(
        SelectedColumns,
        {
            {"base_ride_charge_inr", Currency.Type},
            {"misc_charge_inr", Currency.Type},
            {"total_recorded_fare_inr", Currency.Type},
            {"fare_per_km_inr", Currency.Type}
        }
    )
in
    TypedMoney
```

### Storage & Refresh Behavior
- **Mode**: **Import Mode** (`mode: import` across all `8` tables), chosen for sub-second interactive slicing across `50,000` rows.
- **Refresh Policy**: Manual / scheduled refresh pulls updated rows from PostgreSQL `analytics` into the VertiPaq cache. Import mode is **not** real-time DirectQuery.

---

## 3. Data-Type & Query-Folding Governance

1. **Zero Floating-Point Monetary Types**: Every financial column in `fact_rides.tmdl` is typed as `int64` (`*_paise`) or `decimal` (Fixed Decimal / Currency for `*_inr`, `distance_km`, `implied_speed_kmh`, `fare_per_km_inr`). Zero `double` columns exist anywhere in the Semantic Model (verified automatically by `validate_powerbi.py`).
2. **Full Query Folding**: Because all transformations (normalization, paise conversion, base-locality extraction, 12 quality flags) were already engineered deterministically in PostgreSQL Phases 2–3, every Power Query partition consists solely of source navigation and column projection (`Table.SelectColumns`), guaranteeing 100% native SQL query folding.
3. **Least-Privilege Verification**: Under `rapidopulse_bi_ro`, Power Query can read `analytics.*` exclusively; any attempt to browse or query `raw`, `staging`, or `audit` is denied by PostgreSQL RBAC (`24/24` probes verified in Phase 3).
4. **Git Hygiene**: Local Power BI Desktop state files (`powerbi/**/.pbi/localSettings.json`, `*.abf`) are excluded via `.gitignore`.
