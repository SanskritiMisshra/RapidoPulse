"""Temporal validation: date coverage, missing dates, hourly/DOW uniformity, and timestamp artifacts."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd


def _chi_square_uniform_p_value(observed: np.ndarray) -> dict[str, float | int]:
    """Compute Pearson chi-square test against a discrete uniform distribution."""
    k = len(observed)
    total = float(observed.sum())
    if k <= 1 or total <= 0:
        return {"chi2": 0.0, "df": 0, "p_value": 1.0}
    expected = total / k
    chi2 = float(np.sum(((observed - expected) ** 2) / expected))
    df = k - 1
    # Upper regularized incomplete gamma Q(df/2, chi2/2) via Wilson-Hilferty normal approx
    # plus exact series for small x; accurate for df >= 6 and diagnostic reporting.
    a = df / 2.0
    x = chi2 / 2.0
    if x <= 0:
        p_val = 1.0
    else:
        # Series / continued fraction for exact Q(a, x)
        if x < a + 1.0:
            ap = a
            term = 1.0 / a
            summ = term
            for _ in range(1000):
                ap += 1.0
                term *= x / ap
                summ += term
                if abs(term) < abs(summ) * 1e-14:
                    break
            p_lower = summ * math.exp(-x + a * math.log(x) - math.lgamma(a))
            p_val = max(0.0, min(1.0, 1.0 - p_lower))
        else:
            b = x + 1.0 - a
            c = 1.0 / 1e-30
            d = 1.0 / b
            h = d
            for i in range(1, 1000):
                an = -i * (i - a)
                b += 2.0
                d = an * d + b
                if abs(d) < 1e-30:
                    d = 1e-30
                c = b + an / c
                if abs(c) < 1e-30:
                    c = 1e-30
                d = 1.0 / d
                delta = d * c
                h *= delta
                if abs(delta - 1.0) < 1e-14:
                    break
            p_val = max(0.0, min(1.0, math.exp(-x + a * math.log(x) - math.lgamma(a)) * h))
    return {"chi2": round(chi2, 4), "df": int(df), "p_value": round(p_val, 6)}


def profile_temporal(
    df_raw: pd.DataFrame,
    date_col: str = "date",
    time_col: str | None = "time",
    service_col: str | None = "services",
) -> dict[str, Any]:
    """Audit dates, times, missing calendar days, microsecond artifacts, and seasonality limits."""
    n_rows = int(len(df_raw))
    parsed_dates = pd.to_datetime(df_raw[date_col], format="%Y-%m-%d", errors="coerce")
    invalid_date_count = int(parsed_dates.isna().sum())

    valid_dates = parsed_dates.dropna()
    min_date = valid_dates.min()
    max_date = valid_dates.max()
    expected_range = pd.date_range(min_date, max_date, freq="D")
    observed_dates = set(valid_dates.dt.normalize().unique())
    missing_dates = sorted(
        d.strftime("%Y-%m-%d") for d in expected_range if d not in observed_dates
    )

    daily_counts = valid_dates.dt.strftime("%Y-%m-%d").value_counts().sort_index()
    daily_stats = {
        "min_rides_per_day": int(daily_counts.min()),
        "max_rides_per_day": int(daily_counts.max()),
        "mean_rides_per_day": round(float(daily_counts.mean()), 2),
        "std_rides_per_day": round(float(daily_counts.std(ddof=1)), 2),
        "cv_pct": round(100.0 * float(daily_counts.std(ddof=1)) / float(daily_counts.mean()), 2),
    }
    daily_chi2 = _chi_square_uniform_p_value(daily_counts.to_numpy(dtype=float))

    # Monthly completeness breakdown
    monthly_breakdown: list[dict[str, Any]] = []
    for period, grp in valid_dates.groupby(valid_dates.dt.to_period("M")):
        days_in_month = int(period.days_in_month)
        observed_days = int(grp.dt.day.nunique())
        monthly_breakdown.append(
            {
                "year_month": str(period),
                "ride_count": int(len(grp)),
                "observed_days": observed_days,
                "calendar_days_in_month": days_in_month,
                "is_complete_calendar_month": observed_days == days_in_month,
                "first_date": grp.min().strftime("%Y-%m-%d"),
                "last_date": grp.max().strftime("%Y-%m-%d"),
            }
        )

    # Day of week distribution
    dow_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    dow_counts_raw = valid_dates.dt.day_name().value_counts()
    dow_days_present = valid_dates.drop_duplicates().dt.day_name().value_counts()
    dow_distribution = {}
    for day in dow_order:
        cnt = int(dow_counts_raw.get(day, 0))
        n_days = int(dow_days_present.get(day, 0))
        dow_distribution[day] = {
            "ride_count": cnt,
            "pct_of_valid": round(100.0 * cnt / len(valid_dates), 4) if len(valid_dates) else 0.0,
            "calendar_occurrences": n_days,
            "avg_rides_per_occurrence": round(cnt / n_days, 2) if n_days else 0.0,
        }
    dow_avg_arr = np.array([dow_distribution[d]["avg_rides_per_occurrence"] for d in dow_order])
    weekday_avg = float(np.mean(dow_avg_arr[:5]))
    weekend_avg = float(np.mean(dow_avg_arr[5:]))

    # Time parsing and microsecond artifact audit
    time_audit: dict[str, Any] = {}
    if time_col and time_col in df_raw.columns:
        combined_str = df_raw[date_col].astype(str) + " " + df_raw[time_col].astype(str)
        combined_ts = pd.to_datetime(combined_str, format="mixed", errors="coerce")
        invalid_ts_count = int(combined_ts.isna().sum())
        valid_ts = combined_ts.dropna()

        # Microsecond string check
        raw_time = df_raw[time_col].astype(str)
        micro_parts = raw_time.str.extract(r"\.(\d+)$")[0]
        distinct_micro = int(micro_parts.nunique(dropna=True))
        top_micro = {str(k): int(v) for k, v in micro_parts.value_counts().head(5).items()}

        hour_counts = valid_ts.dt.hour.value_counts().reindex(range(24), fill_value=0)
        hourly_distribution = {
            f"{h:02d}": {
                "ride_count": int(hour_counts.loc[h]),
                "pct_of_valid": round(100.0 * int(hour_counts.loc[h]) / len(valid_ts), 4),
            }
            for h in range(24)
        }
        hourly_chi2 = _chi_square_uniform_p_value(hour_counts.to_numpy(dtype=float))

        # Check peak vs off-peak ratio (8-10 AM & 5-8 PM vs 1-4 AM)
        commute_hours = [8, 9, 10, 17, 18, 19, 20]
        overnight_hours = [1, 2, 3, 4]
        commute_avg = float(hour_counts.loc[commute_hours].mean())
        overnight_avg = float(hour_counts.loc[overnight_hours].mean())

        time_audit = {
            "earliest_timestamp": valid_ts.min().isoformat(sep=" "),
            "latest_timestamp": valid_ts.max().isoformat(sep=" "),
            "invalid_timestamp_count": invalid_ts_count,
            "rows_with_fractional_seconds": int(micro_parts.notna().sum()),
            "distinct_microsecond_suffixes": distinct_micro,
            "top_microsecond_suffixes": top_micro,
            "hourly_distribution": hourly_distribution,
            "hourly_uniformity_chi2": hourly_chi2,
            "commute_vs_overnight_hourly_avg": {
                "commute_hours_08_10_17_20_avg": round(commute_avg, 2),
                "overnight_hours_01_04_avg": round(overnight_avg, 2),
                "ratio_commute_to_overnight": round(commute_avg / overnight_avg, 4) if overnight_avg else None,
            },
        }

    # Optional service-mix temporal drift check
    service_by_month = None
    if service_col and service_col in df_raw.columns:
        tmp = pd.DataFrame(
            {"month": valid_dates.dt.to_period("M").astype(str), "service": df_raw.loc[valid_dates.index, service_col]}
        )
        ct = pd.crosstab(tmp["month"], tmp["service"], normalize="index") * 100.0
        service_by_month = {
            m: {s: round(float(ct.loc[m, s]), 2) for s in sorted(ct.columns)}
            for m in sorted(ct.index)
        }

    return {
        "row_count": n_rows,
        "invalid_date_count": invalid_date_count,
        "earliest_date": min_date.strftime("%Y-%m-%d"),
        "latest_date": max_date.strftime("%Y-%m-%d"),
        "calendar_span_days_inclusive": int((max_date - min_date).days + 1),
        "distinct_dates_count": int(len(observed_dates)),
        "missing_dates_count": int(len(missing_dates)),
        "missing_dates": missing_dates,
        "daily_volume_stats": daily_stats,
        "daily_uniformity_chi2": daily_chi2,
        "daily_counts": {str(k): int(v) for k, v in daily_counts.items()},
        "monthly_breakdown": monthly_breakdown,
        "day_of_week_distribution": dow_distribution,
        "weekday_vs_weekend": {
            "weekday_avg_per_day": round(weekday_avg, 2),
            "weekend_avg_per_day": round(weekend_avg, 2),
            "ratio_weekday_to_weekend": round(weekday_avg / weekend_avg, 4) if weekend_avg else None,
        },
        "time_audit": time_audit,
        "service_mix_pct_by_month": service_by_month,
    }
