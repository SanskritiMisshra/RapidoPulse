-- RapidoPulse Phase 3: Dimensional Star Schema — Dimension Tables (analytics schema)
-- All dimensions are derived strictly from verified staging.rides_cleaned values.
-- Zero fabricated services, payment channels, GPS coordinates, or synthetic rush-hour claims.

-- 1. analytics.dim_date (61 rows: 2024-06-17 to 2024-08-16; distinguishes complete July vs partial June/August)
CREATE TABLE IF NOT EXISTS analytics.dim_date (
    date_key                    INTEGER PRIMARY KEY,
    actual_date                 DATE NOT NULL UNIQUE,
    day_of_month                SMALLINT NOT NULL CHECK (day_of_month BETWEEN 1 AND 31),
    day_of_week_num             SMALLINT NOT NULL CHECK (day_of_week_num BETWEEN 0 AND 6),
    day_name                    VARCHAR(16) NOT NULL,
    month_num                   SMALLINT NOT NULL CHECK (month_num BETWEEN 1 AND 12),
    month_name                  VARCHAR(16) NOT NULL,
    year_month                  CHAR(7) NOT NULL,
    quarter_num                 SMALLINT NOT NULL CHECK (quarter_num BETWEEN 1 AND 4),
    quarter_label               CHAR(7) NOT NULL,
    year_num                    SMALLINT NOT NULL,
    iso_week_num                SMALLINT NOT NULL CHECK (iso_week_num BETWEEN 1 AND 53),
    is_weekend                  BOOLEAN NOT NULL,
    is_complete_month           BOOLEAN NOT NULL,
    month_completeness_label    VARCHAR(24) NOT NULL
                                    CHECK (month_completeness_label IN ('Complete Month', 'Partial Month'))
);

COMMENT ON TABLE analytics.dim_date IS 'Calendar date dimension (61 dates: 2024-06-17 to 2024-08-16). Explicitly flags complete July (31/31d) vs partial June (14/30d) and August (16/31d).';

-- 2. analytics.dim_time (1,440 rows: minute-of-day grain 00:00..23:59; neutral clock-block classification)
CREATE TABLE IF NOT EXISTS analytics.dim_time (
    time_key                    SMALLINT PRIMARY KEY CHECK (time_key BETWEEN 0 AND 2359),
    hour_24                     SMALLINT NOT NULL CHECK (hour_24 BETWEEN 0 AND 23),
    minute_of_hour              SMALLINT NOT NULL CHECK (minute_of_hour BETWEEN 0 AND 59),
    minute_of_day               SMALLINT NOT NULL UNIQUE CHECK (minute_of_day BETWEEN 0 AND 1439),
    time_label                  CHAR(5) NOT NULL UNIQUE,
    hour_bucket                 VARCHAR(16) NOT NULL,
    time_of_day_classification  VARCHAR(32) NOT NULL
                                    CHECK (time_of_day_classification IN (
                                        'Late Night (00-05)',
                                        'Morning (06-11)',
                                        'Afternoon (12-17)',
                                        'Evening (18-23)'
                                    ))
);

COMMENT ON TABLE analytics.dim_time IS 'Minute-of-day time dimension (1,440 rows, time_key=HHMM). Uses neutral clock blocks rather than peak/rush labels because synthetic hourly distribution is flat (chi2 p=0.455).';

-- 3. analytics.dim_service (5 source service categories; separates Passenger Mobility vs Parcel Logistics)
CREATE TABLE IF NOT EXISTS analytics.dim_service (
    service_key                 SMALLINT PRIMARY KEY,
    original_service_name       VARCHAR(32) NOT NULL UNIQUE,
    service_line                VARCHAR(32) NOT NULL
                                    CHECK (service_line IN ('Passenger Mobility', 'Parcel Logistics')),
    display_name                VARCHAR(48) NOT NULL UNIQUE,
    is_parcel_service           BOOLEAN NOT NULL
);

COMMENT ON TABLE analytics.dim_service IS 'Service dimension for the 5 exact source categories (no fabricated categories). Separates Passenger Mobility from Parcel Logistics.';

-- 4. analytics.dim_ride_status (2 source statuses: completed, cancelled)
CREATE TABLE IF NOT EXISTS analytics.dim_ride_status (
    status_key                  SMALLINT PRIMARY KEY,
    original_status             VARCHAR(16) NOT NULL UNIQUE,
    display_status              VARCHAR(24) NOT NULL UNIQUE,
    is_completed                BOOLEAN NOT NULL,
    is_cancelled                BOOLEAN NOT NULL,
    CONSTRAINT chk_dim_status_exclusive CHECK (is_completed = NOT is_cancelled)
);

COMMENT ON TABLE analytics.dim_ride_status IS 'Booking completion outcome dimension (completed vs cancelled; no customer/driver attribution exists in source).';

-- 5. analytics.dim_payment_method (4 observed digital rails + Not Applicable (Cancelled); zero fabricated Cash/Card rows)
CREATE TABLE IF NOT EXISTS analytics.dim_payment_method (
    payment_method_key          SMALLINT PRIMARY KEY,
    payment_method_clean        VARCHAR(40) NOT NULL UNIQUE,
    payment_channel_group       VARCHAR(32) NOT NULL
                                    CHECK (payment_channel_group IN ('Digital / UPI-Wallet', 'Not Applicable')),
    is_applicable_payment       BOOLEAN NOT NULL
);

COMMENT ON TABLE analytics.dim_payment_method IS 'Normalized payment dimension (Paytm, GPay, Amazon Pay, QR scan, Not Applicable (Cancelled)). Cash and Card are absent in source and intentionally not fabricated.';

-- 6. analytics.dim_location (13,364 distinct locality strings; role-playing for pickup & drop; zero GPS coordinates)
CREATE TABLE IF NOT EXISTS analytics.dim_location (
    location_key                        INTEGER PRIMARY KEY,
    original_locality_name              VARCHAR(128) NOT NULL UNIQUE,
    derived_base_locality               VARCHAR(128) NOT NULL,
    extracted_suffix                    VARCHAR(64) NOT NULL,
    is_locality_normalized              BOOLEAN NOT NULL,
    is_synthetic_non_bangalore_suffix   BOOLEAN NOT NULL,
    is_duplicate_generator_base_locality BOOLEAN NOT NULL
);

COMMENT ON TABLE analytics.dim_location IS 'Role-playing locality dimension (13,364 raw strings mapped to 152 derived base Bangalore localities). Zero GPS coordinates or polygons fabricated. Explicitly flags the 7 generator-duplicated base localities (Kothanur, Ramamurthy Nagar, Banaswadi, Kalyan Nagar, HRBR Layout, Hulimavu, Gottigere).';
