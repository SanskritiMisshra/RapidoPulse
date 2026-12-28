# RapidoPulse — Phase 1 Statistical Analysis Report (SciPy)

**Engine**: `scipy.stats` (`SciPy 1.17.1`), `src/rapidopulse/eda/statistical_analysis.py`  
**Significance Level**: `alpha = 0.05` (two-sided where applicable)  
**Machine-Readable Outputs**: [`artifacts/phase1_statistical_tests.json`](artifacts/phase1_statistical_tests.json), [`artifacts/statistical_hypothesis_tests.csv`](artifacts/statistical_hypothesis_tests.csv), [`artifacts/distribution_outlier_profiles.csv`](artifacts/distribution_outlier_profiles.csv)

> **Statistical Governance Principle**: Correlation **never** implies causation. Furthermore, with large sample sizes (`n = 44,964–50,000`), trivial random fluctuations can occasionally cross `p < 0.05` while explaining `< 0.02%` of variance (`R^2`). Every test below evaluates both **statistical significance (`p-value`)** and **practical effect size**.

---

## 1. Formal Hypothesis Test Summary (14 Tests)

| ID | Topic | Test Used | Sample Filter (`N`) | Null Hypothesis (`H0`) | Alternative (`H1`) | Test Statistic | P-Value | Effect Size / Detail | Decision (`alpha=0.05`) |
|---|---|---|---|---|---|---:|---:|---|---|
| **STAT-01** | Fare vs Distance (Linear) | Pearson `r` (`pearsonr`) | Completed (`44,964`) | `rho(total_fare, distance) = 0` | `rho != 0` | `r = -0.004726` | `0.316244` | `R^2 = 0.000022` | **Fail to reject H0** |
| **STAT-02** | Fare vs Distance (Monotonic) | Spearman `rho` (`spearmanr`) | Completed (`44,964`) | `rho_s(total_fare, distance) = 0` | `rho_s != 0` | `rho = -0.004830` | `0.305739` | `\|rho\| = 0.00483` | **Fail to reject H0** |
| **STAT-03** | Fare vs Duration | Pearson `r` & Spearman `rho` | Completed (`44,964`) | `rho(total_fare, duration) = 0` | `rho != 0` | `r = -0.013001` | `0.005837` | `rho = -0.013011` (`p=0.0058`), `R^2 = 0.000169` | **Reject H0 (negligible noise)** |
| **STAT-04** | Distance vs Duration | Pearson `r` (`pearsonr`) | Completed (`44,964`) | `rho(distance, duration) = 0` | `rho != 0` | `r = +0.007915` | `0.093273` | All-rows `r = +0.008928` (`p=0.0459`), `R^2 = 0.000063` | **Fail to reject H0** |
| **STAT-05** | Fare Across 5 Services | Kruskal-Wallis `H` & One-Way ANOVA `F` | Completed (`44,964`) | Equal fare distribution across 5 services | At least 1 service differs | `H = 1.0237` | `0.906186` | ANOVA `F = 0.2614` (`p = 0.9028`) | **Fail to reject H0** |
| **STAT-06** | Distance & Duration Across 5 Services | Kruskal-Wallis `H` (`kruskal`) | Completed (`44,964`) | Equal distance & duration across 5 services | At least 1 service differs | `H = 2.7237` (dist) | `0.605069` | Duration `H = 7.5076` (`p = 0.1114`) | **Fail to reject H0** |
| **STAT-07** | Passenger vs Parcel Fare | Mann-Whitney `U` (`mannwhitneyu`) | Completed (`38,217` vs `6,747`) | Equal fare distribution for Passenger & Parcel | Distributions differ | `U = 129,238,074.5` | `0.750140` | Medians `545.16` vs `543.79` | **Fail to reject H0** |
| **STAT-08** | Cancellation Rate × Service | Chi-Square Independence (`chi2_contingency`) | All (`50,000`) | Cancellation status independent of service | Cancellation rate depends on service | `chi2 = 4.8249` (`df=4`) | `0.305745` | Cramer's `V = 0.00982` | **Fail to reject H0** |
| **STAT-09** | Payment Method × Service | Chi-Square Independence (`chi2_contingency`) | Completed (`44,964`) | Payment rail independent of service | Payment mix varies by service | `chi2 = 9.7595` (`df=12`) | `0.637054` | Cramer's `V = 0.00851` | **Fail to reject H0** |
| **STAT-10** | Hourly Uniformity (24 Hours) | Chi-Square GOF (`chisquare`) | All (`50,000`, 24 bins) | Flat uniform `2,083.33` rides/hr | Rush-hour peaks / troughs exist | `chi2 = 23.0963` (`df=23`) | `0.455158` | Min `2,000`, Max `2,185` | **Fail to reject H0** |
| **STAT-11** | Daily Uniformity (61 Days) | Chi-Square GOF (`chisquare`) | All (`61` days) | Flat uniform `819.67` rides/day | Trend, event, or DOW variation exists | `chi2 = 48.0795` (`df=60`) | `0.866066` | Std `25.63`, CV `3.13%` | **Fail to reject H0** |
| **STAT-12** | Weekday vs Weekend Daily Rate | Welch Two-Sample `t` (`ttest_ind`) | Daily (`45` WD vs `16` WE) | Equal mean daily bookings | Weekday != Weekend daily rate | `t = -0.0905` | `0.928706` | `819.47` vs `820.25` rides/day | **Fail to reject H0** |
| **STAT-13** | Speed >60 km/h Rate × Service | Chi-Square Independence (`chi2_contingency`) | All (`50,000`) | Equal >60 km/h rate across 5 services | Anomaly rate varies by service | `chi2 = 4.9381` (`df=4`) | `0.293705` | Overall `15.12%` (`14.63%–15.59%`) | **Fail to reject H0** |
| **STAT-14** | Continuous Uniformity Proof | Kolmogorov-Smirnov (`kstest`) | `50,000` / `44,964` | `dist~U(1,50)`, `ride_charge~U(50,1000)`, `misc~U(0,50)` | Empirical CDFs deviate from Uniform | `D = 0.002917` (dist) | `0.787437` | `ride_charge D=0.00644 (p=0.0477)`; `misc D=0.00351 (p=0.6348)` | **Fail to reject H0** |

---

## 2. Detailed Interpretation & Simulated-Data Caveats

### 2.1 Why `STAT-03` (`p = 0.0058`) Is NOT a Real Pricing Relationship
`STAT-03` (Completed `total_fare` vs `duration`) returns `r = -0.013001`, `p = 0.005837`. A naive analyst might misreport *"longer rides cause lower fares."* In reality:
- `R^2 = 0.000169` means duration explains **0.017% of fare variance** (99.983% unexplained).
- With `n = 44,964`, standard error of `r` is `1 / sqrt(44962) = 0.0047`, so a random draw just `2.75` standard errors from zero (`-0.013`) crosses `p < 0.05` by chance across 14 simultaneous tests (under Bonferroni correction `alpha_adj = 0.05 / 14 = 0.00357`, `p = 0.0058` is **not** even significant!).
- Similarly, in `STAT-14`, `ride_charge` KS `p = 0.0477` reflects tiny `0.01` rounding quantization and sampling fluctuation (`D = 0.00644` max CDF deviation, < 0.65 percentage points).

### 2.2 Mathematical Proof of the 15.12% Speed Anomaly Rate
Under independent uniform draws `D ~ U(1, 50)` km and `T ~ DiscreteUniform(10, 119)` min, the theoretical probability `P(D / (T/60) > 60) = P(D > T)` is approximately `15.1%`. Our observed overall rate (`15.12%`) and complete uniformity across all 5 services (`STAT-13`, `p = 0.2937`) prove the speed anomalies are a direct mathematical consequence of independent uniform generation rather than vehicle-specific GPS malfunction.

---

## 3. Distribution Shape & Outlier Profile (Raw Uniform vs Derived Heavy-Tailed Ratios)

| Variable | Valid `N` | Mean | Median | Std Dev | Skewness | Excess Kurtosis | IQR 1.5× Outliers (%) | \|Z\| > 3 Outliers (%) | Shape Diagnosis |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `distance` (km, all) | 50,000 | 25.53 | 25.46 | 14.18 | -0.0004 | **-1.2046** | 0 (0.00%) | 0 (0.00%) | Textbook Continuous Uniform (theoretical kurtosis = `-1.20`) |
| `duration` (min, all) | 50,000 | 64.32 | 64.00 | 31.85 | +0.0096 | **-1.2051** | 0 (0.00%) | 0 (0.00%) | Textbook Discrete Uniform (`10..119`) |
| `ride_charge` (INR, comp) | 44,964 | 522.43 | 520.03 | 274.73 | +0.0131 | **-1.2068** | 0 (0.00%) | 0 (0.00%) | Textbook Continuous Uniform (`50..1000`) |
| `misc_charge` (INR, comp) | 44,964 | 24.96 | 25.07 | 14.46 | -0.0013 | **-1.2051** | 0 (0.00%) | 0 (0.00%) | Textbook Continuous Uniform (`0..50`) |
| `total_fare` (INR, comp) | 44,964 | 547.39 | 544.92 | 275.09 | +0.0132 | **-1.2009** | 0 (0.00%) | 0 (0.00%) | Sum of two independent uniforms (`U(50,1000) + U(0,50)`) |
| `implied_speed_kmh` (comp) | 44,964 | 35.25 | 23.81 | 38.04 | **+2.6270** | **+8.7488** | **3,892 (8.66%)** | **1,153 (2.56%)** | Heavy right-skewed ratio distribution (`U / U`) |
| `fare_per_km` (INR/km, comp) | 44,964 | 43.76 | 21.54 | 74.61 | **+5.0450** | **+33.7814** | **4,988 (11.09%)** | **1,003 (2.23%)** | Extreme right-skewed ratio distribution (`U / U`) |

**Key Methodological Takeaway**: Relying only on univariate IQR/Z-score checks would conclude *"0 outliers in the dataset!"* Evaluating excess kurtosis (`-1.20` uniform signature) alongside bivariate ratios (`implied_speed_kmh` kurtosis `+8.75`, `fare_per_km` kurtosis `+33.78`) is essential to expose hidden synthetic/telemetry defects.
