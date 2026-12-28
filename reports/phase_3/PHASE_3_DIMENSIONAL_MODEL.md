# RapidoPulse — Phase 3 Dimensional Star Schema Model

**Schema**: `analytics` (PostgreSQL `17.12`, database `rapidopulse`)  
**Source**: `staging.rides_cleaned` (`50,000` validated rows; unmodified)  
**Fact Grain**: **Exactly 1 row per `ride_id`** (`50,000` rows; zero dropped cancelled or quality-flagged bookings)

> **Provenance & Governance Disclosure**: This dimensional model powers independent analytics on a **verified synthetic Bangalore Rapido-themed dataset** (MIT License). All financial measures represent **Gross Completed Booking Value (Assumed INR)** — never Rapido net revenue, commission, or profit. No driver, customer, GPS coordinate, or missing payment-rail data was fabricated.

---

## 1. Star Schema Entity-Relationship Diagram

```mermaid
erDiagram
    dim_date ||--o{ fact_rides : "date_key (1:N)"
    dim_time ||--o{ fact_rides : "time_key (1:N)"
    dim_service ||--o{ fact_rides : "service_key (1:N)"
    dim_ride_status ||--o{ fact_rides : "status_key (1:N)"
    dim_payment_method ||--o{ fact_rides : "payment_method_key (1:N)"
    dim_location ||--o{ fact_rides : "pickup_location_key (Role 1: Pickup)"
    dim_location ||--o{ fact_rides : "drop_location_key (Role 2: Drop)"

    dim_date {
        INTEGER date_key PK "YYYYMMDD (61 rows)"
        DATE actual_date UK "2024-06-17 to 2024-08-16"
        SMALLINT day_of_month
        VARCHAR day_name
        SMALLINT month_num
        VARCHAR month_name
        CHAR year_month
        SMALLINT quarter_num
        SMALLINT year_num
        SMALLINT iso_week_num
        BOOLEAN is_weekend
        BOOLEAN is_complete_month "TRUE=July only"
    }

    dim_time {
        SMALLINT time_key PK "HHMM (1,440 rows)"
        SMALLINT hour_24
        SMALLINT minute_of_hour
        SMALLINT minute_of_day UK
        CHAR time_label UK "00:00..23:59"
        VARCHAR hour_bucket
        VARCHAR time_of_day_classification "Neutral clock blocks"
    }

    dim_service {
        SMALLINT service_key PK "5 rows"
        VARCHAR original_service_name UK
        VARCHAR service_line "Passenger vs Parcel"
        VARCHAR display_name UK
        BOOLEAN is_parcel_service
    }

    dim_ride_status {
        SMALLINT status_key PK "2 rows"
        VARCHAR original_status UK "completed / cancelled"
        VARCHAR display_status UK
        BOOLEAN is_completed
        BOOLEAN is_cancelled
    }

    dim_payment_method {
        SMALLINT payment_method_key PK "5 rows (no Cash/Card)"
        VARCHAR payment_method_clean UK
        VARCHAR payment_channel_group
        BOOLEAN is_applicable_payment
    }

    dim_location {
        INTEGER location_key PK "13,364 rows (no GPS)"
        VARCHAR original_locality_name UK
        VARCHAR derived_base_locality "152 Bangalore areas"
        VARCHAR extracted_suffix "88 suffixes"
        BOOLEAN is_locality_normalized
        BOOLEAN is_synthetic_non_bangalore_suffix
        BOOLEAN is_duplicate_generator_base_locality "7 areas (~2x)"
    }

    fact_rides {
        CHAR ride_id PK "50,000 rows (1:1 grain)"
        INTEGER date_key FK
        SMALLINT time_key FK
        SMALLINT service_key FK
        SMALLINT status_key FK
        SMALLINT payment_method_key FK
        INTEGER pickup_location_key FK
        INTEGER drop_location_key FK
        NUMERIC distance_km
        SMALLINT duration_min
        NUMERIC implied_speed_kmh
        NUMERIC fare_per_km_inr
        NUMERIC base_ride_charge_inr
        NUMERIC misc_charge_inr
        NUMERIC total_recorded_fare_inr
        BIGINT base_ride_charge_paise
        BIGINT misc_charge_paise
        BIGINT total_fare_paise
        BOOLEAN is_completed
        BOOLEAN is_cancelled
        BOOLEAN is_parcel_service
        BOOLEAN quality_flags_12x "All 12 preserved"
    }
```

---

## 2. Key Dimensional Modeling Decisions

| Table | Row Count | Grain & Surrogate Key Strategy | Governance Rationale |
|---|---:|---|---|
| `analytics.dim_date` | `61` | Smart integer `YYYYMMDD` (`20240617`–`20240816`) | Explicit `is_complete_month` separates complete July (`31/31d`) from partial June (`14/30d`) and August (`16/31d`). |
| `analytics.dim_time` | `1,440` | Minute-of-day smart integer `HHMM` (`0`–`2359`) | Eliminates 38,006-row second-level cardinality bloat while keeping exact minute precision and neutral 6-hour clock blocks (no fabricated peak/rush claims). |
| `analytics.dim_service` | `5` | Deterministic integer `1..5` | Exact 5 source services (`auto`, `bike`, `bike lite`, `cab economy`, `parcel`) classified into `Passenger Mobility` vs `Parcel Logistics`. |
| `analytics.dim_ride_status` | `2` | Deterministic integer `1..2` | Binary `completed` / `cancelled`; avoids fabricating customer/driver cancellation attribution. |
| `analytics.dim_payment_method` | `5` | Deterministic integer `1..5` | 4 digital rails (`Amazon Pay`, `GPay`, `Paytm`, `QR scan`) + `Not Applicable (Cancelled)`. Zero fabricated Cash/Card records. |
| `analytics.dim_location` | `13,364` | Deterministic integer `1..13,364` | Role-playing for pickup (`pickup_location_key`) and drop (`drop_location_key`); preserves original strings + 152 derived base localities + flags the 7 generator-duplicated base areas. Zero fabricated GPS coordinates or polygons. |
| `analytics.fact_rides` | `50,000` | Degenerate PK `ride_id` (`CHAR(18)`) | 1:1 exact booking grain with `BIGINT` paise + `NUMERIC(10,2)` INR (zero floats), all 12 quality flags preserved, and 48% smaller heap (`11.65 MB`) than staging (`22.48 MB`). |

---

## 3. Fan-Out Prevention Strategy

1. Every dimension join from `fact_rides` is a strict **N:1 foreign-key join** on a `PRIMARY KEY`, making fact multiplication impossible.
2. For role-playing locality analysis (`analytics.vw_pickup_drop_locality_analysis`), pickup metrics and drop metrics are pre-aggregated in two separate CTEs (`pickup_agg`, `drop_agg`) before a `FULL OUTER JOIN` on `derived_base_locality` — verified by `STAR-010` (`pickup_bookings = 50,000` and `drop_bookings = 50,000`) and `P3-FIN-009` (`pickup_gross = drop_gross = INR 24,612,983.05`).
