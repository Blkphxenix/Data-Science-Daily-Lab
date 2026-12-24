# Industrial Predictive Maintenance & Downtime Risk ML

> **Language:** [Español](./README.md) | **English**

![Track](https://img.shields.io/badge/track-Applied%20ML-E60012?style=flat)
![Stack](https://img.shields.io/badge/python-Scikit--Learn-3776AB?style=flat)
![Data](https://img.shields.io/badge/IIoT-Synthetic%20Telemetry-334155?style=flat)
![Sample](https://img.shields.io/badge/sample-850%20simulated%20cycles-181717?style=flat)

> **Data & Methodology:** This case study uses a deterministic synthetically generated IIoT telemetry dataset (`850` inspection cycles produced via fixed seed) designed to simulate asymmetric maintenance economics—planned preventive maintenance (`$420` per dispatch) vs. unplanned line breakdowns (`$3,600–$5,900` base cost by asset criticality)—and practice `Scikit-Learn` classification and threshold cost optimization. All reported metrics reflect this simulated scenario and are not actual plant records.

## Problem Context

In discrete manufacturing and continuous process lines, scheduling repairs using static shop-floor thresholds (`spindle_temp_c >= 80°C` or `vibration_rms_mms >= 6.2 mm/s`) or slicing failure probabilities (*P(7d failure)*) at the default `t = 0.50` cutoff heavily underprices false negatives: missing an impending failure incurs an average unplanned breakdown cost of **`$4,986`** in the holdout set, compared against **`$420`** for a planned preventive dispatch (~`11.9×` cost asymmetry). This case evaluates **850 operating cycles** across four equipment classes (`CNC_Mill`, `Hydraulic_Press`, `Rotary_Compressor`, `Packaging_Robot`) to quantify 7-day breakdown drivers and calibrate the cost-minimizing decision cutoff.

---

## Quantitative Results (Simulated Scenario)

### 1. Fleet Telemetry & Risk Segmentation (`n = 850`)

Across **850 simulated inspection cycles**, **290 failures occurred within 7 days (`34.12%`)**, representing **`$1,451,284.47`** in total unplanned breakdown exposure.

| Dimension / Segment | Cycles (`n`) | 7d Failures | Failure Rate | Breakdown Exposure / Analytical Takeaway |
| :--- | :---: | :---: | :---: | :--- |
| **Total Fleet** | `850` | `290` | **`34.12%`** | **`$1,451,284.47`** total unplanned breakdown exposure. |
| **Tier `Condition_Based`** | `295` | `44` | **`14.92%`** | `$221,869.81` (`3.80×` lower failure rate vs. `Reactive_Deferred`). |
| **Tier `Scheduled_Standard`** | `382` | `148` | `38.74%` | `$746,853.70` exposure (`51.46%` of total fleet downtime cost). |
| **Tier `Reactive_Deferred`** | `173` | `98` | **`56.65%`** | `$482,560.96`; deferring maintenance sharply compounds failure odds. |
| **Hours Since PM `0–250h`** | `114` | `2` | **`1.75%`** | `$11,093.62`; early post-service low-wear operating window. |
| **Hours Since PM `251–450h`** | `310` | `36` | `11.61%` | `$182,429.19`; moderate wear transition zone. |
| **Hours Since PM `451–650h`** | `322` | `163` | **`50.62%`** | **`$817,343.67`** (`56.32%` of total simulated fleet exposure). |
| **Hours Since PM `651h+`** | `104` | `89` | **`85.58%`** | `$440,417.99` (**48.9×** higher failure incidence vs. `0–250h`). |
| **7d Alarms (`0` / `1–2` / `3+`)** | `353` / `402` / `95` | `51` / `165` / `74` | `14.45%` / `41.04%` / **`77.89%`** | `3+` weekly alarms elevate 7-day breakdown incidence by **5.39×**. |
| **Vibration (`<5.5` vs `>=5.5 mm/s`)** | `497` / `353` | `81` / `209` | `16.30%` vs **`59.21%`** | Vibration `>=5.5 mm/s` concentrates **`$1,062,918.75`** (`73.24%` of impact). |

### 2. Model Benchmark & Cost-Threshold Optimization (`Test n = 170`)

On the deterministic **80/20** split (`Train n = 680`, `Test n = 170` with `58` failures = `34.12%` and Run-to-Failure exposure of **`$289,188.60`**), **L2 Logistic Regression** outperformed tree ensembles on both discrimination and probability calibration (`CV5 ROC-AUC = 0.9123`, **`Test ROC-AUC = 0.9278`**, **`PR-AUC = 0.8775`**, **`Brier Score = 0.0996`**; vs. `RandomForestClassifier` at `0.9179` ROC-AUC and `GradientBoostingClassifier` at `0.9130` ROC-AUC).

| Policy / Cutoff (`P >= t`) | `TP / FP / TN / FN` | Precision | Recall | `F1-Score` | PM Dispatch (`$420`) | Missed Breakdowns | Total Simulated Cost |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Run-to-Failure (No PM)** | `0 / 0 / 112 / 58` | `—` | `0.00%` | `—` | `$0.00` | `$289,188.60` | **`$289,188.60`** |
| **Legacy Rule (`temp>=80 OR vib>=6.2`)** | `36 / 16 / 96 / 22` | `69.23%` | `62.07%` | `0.6545` | `$21,840.00` | `$102,935.29` | `$124,775.29` |
| **Logistic `t = 0.50` (Default)** | `43 / 10 / 102 / 15` | **`81.13%`** | `74.14%` | `0.7748` | `$22,260.00` | `$74,175.29` | `$96,435.29` |
| **Logistic `t = 0.35`** | `50 / 14 / 98 / 8` | `78.12%` | `86.21%` | **`0.8197`** | `$26,880.00` | `$40,445.64` | `$67,325.64` |
| **Logistic `t = 0.25`** | `52 / 21 / 91 / 6` | `71.23%` | `89.66%` | `0.7939` | `$30,660.00` | `$30,191.37` | `$60,851.37` |
| **Logistic `t = 0.15`** | `55 / 38 / 74 / 3` | `59.14%` | `94.83%` | `0.7285` | `$39,060.00` | `$14,614.69` | `$53,674.69` |
| **Logistic `t = 0.10` (Economic Optimum)** | `56 / 49 / 63 / 2` | `53.33%` | **`96.55%`** | `0.6871` | `$44,100.00` | **`$8,747.84`** | **`$52,847.84`** |

- In the simulated holdout evaluation, lowering the cutoff to **`t = 0.10`** boosts *Recall* from **`74.14%` to `96.55%`**, cuts missed breakdowns from `15` to `2`, and **simulates a `45.20%` total cost reduction** vs. `t = 0.50` (`$96,435.29` → **`$52,847.84`**) and an **`81.73%` reduction** vs. Run-to-Failure (`$289,188.60`).

### 3. Standardized Feature Drivers

| Predictor | Log-Odds Coefficient (`β`) | Odds Ratio (`+1 SD`) | Operational Interpretation |
| :--- | :---: | :---: | :--- |
| **`alarm_count_7d`** | **`+0.8446`** | **`2.327×`** | Primary leading indicator; each `+1 SD` in alarms more than doubles failure odds. |
| **`operating_hours_since_pm`** | **`+0.8281`** | **`2.289×`** | Second strongest risk driver reflecting cumulative mechanical wear. |
| **`spindle_temp_c`** | **`+0.7379`** | **`2.092×`** | Thermal bearing/spindle overload strongly predictive of 7-day failure. |
| **`asset_class_Rotary_Compressor`** | `-0.5321` | `0.587×` | Lower baseline failure propensity vs. `CNC_Mill` after wear/temp controls. |
| **`asset_class_Packaging_Robot`** | `-0.5017` | `0.606×` | Lower thermal and mechanical stress profile vs. heavy forming/cutting assets. |
| **`vibration_rms_mms`** | **`+0.4663`** | **`1.594×`** | Rotor imbalance or bearing looseness amplifying thermal stress signals. |
| **`motor_current_amp`** | **`+0.3753`** | **`1.455×`** | Elevated amperage draw signaling mechanical friction or load resistance. |
| **`oil_pressure_bar`** | **`-0.3644`** | `0.695×` | Protective factor; lubrication pressure drops elevate breakdown risk. |

---

## Diagnostic Visualizations

![ROC Curves and Maintenance Cost Optimization](./plots/01_roc_and_maintenance_cost_optimization.png)

![Standardized Feature Drivers and Hours Since PM Risk](./plots/02_feature_drivers_and_asset_risk_tiers.png)

---

## Operational Recommendations

1. **Deploy tiered CMMS dispatch (`t = 0.10` alert / `t = 0.25` immediate work order):** Replace the static shop-floor rule and `0.50` default cutoff with automated CMMS triage—schedule rapid condition inspection for `0.10 <= P(failure) < 0.25` and trigger immediate preventive work orders for `P(failure) >= 0.25` (`89.66%` *Recall* with lower technician load).
2. **Enforce a `450h` hard PM ceiling and phase out `Reactive_Deferred`:** Because the `451–650h` wear band accounts for **`56.32%`** (`$817,343.67`) of total exposure and `651h+` hits an **`85.58%`** failure rate, block extended shift scheduling without inspection once an asset exceeds `450` hours or logs `>= 2` weekly alarms.

---

## Execution

- **Deterministic generator:** `./generate_dataset.py` (creates `./data/industrial_asset_telemetry_2026.csv`, `850` rows × `16` columns)
- **Scikit-Learn pipeline:** `./predictive_maintenance_ml_pipeline.py` (trains benchmark classifiers, optimizes threshold cost, exports CSVs to `./output/` and plots to `./plots/`)

```bash
python projects/2026-12-24-industrial-predictive-maintenance-ml/generate_dataset.py
python projects/2026-12-24-industrial-predictive-maintenance-ml/predictive_maintenance_ml_pipeline.py
```

**Verified Script Console Output:**

```text
=== MODEL BENCHMARK (TEST HOLDOUT n=170) ===
                     model  cv5_roc_auc  test_roc_auc  test_pr_auc  brier_score
        LogisticRegression       0.9123        0.9278       0.8775       0.0996
    RandomForestClassifier       0.9079        0.9179       0.8676       0.1105
GradientBoostingClassifier       0.8969        0.9130       0.8580       0.1136

=== LOGISTIC REGRESSION THRESHOLD ECONOMICS ===
 threshold  tp  fp  tn  fn  precision  recall  f1_score  pm_dispatch_usd  missed_breakdown_usd  total_cost_usd  net_savings_vs_rtf_usd
      0.50  43  10 102  15     0.8113  0.7414    0.7748          22260.0              74175.29        96435.29               192753.31
      0.10  56  49  63   2     0.5333  0.9655    0.6871          44100.0               8747.84        52847.84               236340.76

Optimal threshold t=0.10 -> Total Cost=$52,847.84 (-45.20% vs t=0.50 [$96,435.29], -81.73% vs Run-to-Failure [$289,188.60])
```
