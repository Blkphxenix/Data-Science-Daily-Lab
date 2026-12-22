# FinTech Credit Default Risk Scoring & Threshold Optimization ML

> **Language:** [Español](./README.md) | **English**

![Track](https://img.shields.io/badge/track-Applied%20ML-E60012?style=flat)
![Stack](https://img.shields.io/badge/python-Scikit--Learn-3776AB?style=flat)
![Audit](https://img.shields.io/badge/powershell-5.1%2B-5391FE?style=flat)
![Sample](https://img.shields.io/badge/sample-800%20simulated%20applications-181717?style=flat)

> **Data & Methodology:** This case study uses a synthetically generated loan-application dataset designed to simulate asymmetric credit risk (`65% LGD` vs `14% NIM`) and practice `Scikit-Learn` classification and threshold optimization. Reported losses and profit figures reflect the simulated scenario and are not actual lending institution records.

## Problem Context

In digital consumer and SMB lending, approving loan applications via static heuristic cutoffs or defaulting predicted Probability of Default (*PD*) thresholds to `0.50` severely underprices asymmetric credit risk: every false negative incurs an estimated **65% Loss Given Default (*LGD*)** on principal, compared against a **14% Net Interest Margin (*NIM*)** earned on performing loans. This case evaluates **800 loan applications** (`$15,453,800.00` in requested principal) to quantify risk drivers and calibrate the decision threshold maximizing net portfolio profit.

---

## Quantitative Results (Simulated Scenario)

### 1. Portfolio Risk Profile (`n = 800`)

Across **800 applications**, **227 loans defaulted (`28.38%`)**, exposing **`$3,872,900.00`** in defaulted principal (**`$2,517,385.00`** realized loss at `65%` LGD).

| Dimension / Segment | Sample (`n`) | Defaults | Default Rate | Defaulted Principal / Analytical Takeaway |
| :--- | :---: | :---: | :---: | :--- |
| **Total Portfolio** | `800` | `227` | **`28.38%`** | **`$3,872,900.00`** in default (`$2,517,385.00` realized loss at `65%` LGD). |
| **Score `Subprime (<620)`** | `131` | `93` | **`70.99%`** | `$1,394,600.00` (`36.01%` of defaulted capital; **15.85×** vs. `Super-Prime`). |
| **Score `Near-Prime (620–679)`** | `291` | `99` | **`34.02%`** | **`$1,786,200.00`** (**`46.12%`** of total defaulted principal). |
| **Score `Prime (680–739)`** | `244` | `29` | `11.89%` | `$582,300.00` (`15.03%` of defaulted capital). |
| **Score `Super-Prime (740+)`** | `134` | `6` | **`4.48%`** | `$109,800.00` (`2.83%` of defaulted capital). |
| **DTI `< 35%` vs. `>= 35%`** | `412` / `388` | `57` / `170` | `13.83%` vs. **`43.81%`** | Debt-to-income `>= 35%` increases default incidence by **3.17×**. |
| **24m Delinquencies (`0` / `1` / `2+`)** | `569` / `131` / `100` | `111` / `50` / `66` | `19.51%` / `38.17%` / **`66.00%`** | `2+` prior delinquencies elevate default risk **3.38×** vs. clean history. |
| **Loan Purpose (`Debt_Consol.` vs. `Equip.`)** | `255` / `137` | `85` / `30` | **`33.33%`** vs. `21.90%` | Debt consolidation shows highest incidence; `Working_Capital` reaches `28.06%`. |

### 2. Model Evaluation & Economic Threshold Optimization (`Test n = 160`)

On the deterministic **80/20** split (`Train n = 640`, `29.53%` defaults; `Test n = 160`, `38` defaults = `23.75%`, `$2,372,500.00` performing vs. `$607,700.00` defaulted), **L2 Logistic Regression** achieved **`ROC-AUC = 0.8589`**, **`PR-AUC = 0.7682`**, and **`Brier Score = 0.1101`**:

| Policy / Cutoff (`PD >= t`) | `TP / FP / TN / FN` | Precision | Recall | `F1-Score` | Credit Loss (`65%` LGD) | Net Profit (`14%` NIM - LGD) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Unfiltered (Approve All)** | `0 / 122 / 0 / 38` | `—` | `0.00%` | `—` | **`$395,005.00`** | **`-$62,855.00`** |
| **Legacy Rule (`score<620 OR delinq>=2`)** | `25 / 11 / 111 / 13` | `69.44%` | `65.79%` | `0.6757` | `—` | `—` |
| **Logistic `t = 0.50` (Default)** | `24 / 12 / 110 / 14` | **`66.67%`** | `63.16%` | `0.6486` | `$158,665.00` | `$143,847.00` |
| **Logistic `t = 0.35` (Balanced)** | `29 / 19 / 103 / 9` | `60.42%` | `76.32%` | **`0.6744`** | `$111,540.00` | `$174,284.00` |
| **Logistic `t = 0.30`** | `30 / 25 / 97 / 8` | `54.55%` | `78.95%` | `0.6452` | `$102,895.00` | `$169,153.00` |
| **Logistic `t = 0.25` (Economic Optimum)** | `31 / 26 / 96 / 7` | `54.39%` | **`81.58%`** | `0.6526` | **`$95,030.00`** | **`$174,904.00`** |
| **Logistic `t = 0.20` (Conservative)** | `32 / 38 / 84 / 6` | `45.71%` | `84.21%` | `0.5926` | `$83,265.00` | `$158,291.00` |

- On the simulated test portfolio, calibrating the classification threshold to **`t = 0.25`** lifts *Recall* from **`63.16%` to `81.58%`** and **simulates a `40.11%` reduction in modeled credit loss** (`$158,665.00` → **`$95,030.00`** vs. `t = 0.50`), expanding simulated net profit by **`+$31,057.00`**.

### 3. Standardized Feature Drivers

| Predictor | Log-Odds Coefficient (`β`) | Odds Ratio (`+1 SD`) | Effect Direction |
| :--- | :---: | :---: | :--- |
| **`credit_score`** | **`-1.0300`** | `0.357×` | Dominant protective factor lowering default odds. |
| **`dti_pct`** | **`+0.6798`** | **`1.973×`** | Primary risk driver; nearly doubles default odds per `+1 SD`. |
| **`delinquencies_24m`** | **`+0.6515`** | **`1.918×`** | Second strongest risk signal from recent payment delinquency. |
| **`credit_utilization_pct`** | **`+0.5764`** | **`1.780×`** | Revolving liquidity strain strongly predictive of default. |
| **`purpose_Equipment_Lease`** | `-0.1392` | `0.870×` | Lower relative default rate vs. general loan purposes. |
| **`employment_years`** | `-0.0855` | `0.918×` | Longer job tenure marginally lowers default risk. |

---

## Diagnostic Visualizations

![ROC Curves and Economic Threshold Optimization](./plots/01_roc_curves_and_threshold_profit.png)

![Standardized Feature Drivers and Credit Score Tier Exposure](./plots/02_feature_drivers_and_score_tiers.png)

---

## Operational Recommendations

1. **Deploy two-tier economic underwriting (`t = 0.25` / manual review band `0.25–0.35`):** Replace the static `0.50` cutoff and legacy rule with automated approval for `PD < 0.25`, income/DTI document verification for `0.25 <= PD < 0.35`, and automated decline for `PD >= 0.35`.
2. **Principal sizing guardrails on `Near-Prime` (`620–679`) borrowers with `DTI >= 35%`:** Because `Near-Prime` concentrates **`46.12%`** (`$1,786,200.00`) of defaulted principal and `DTI >= 35%` pushes default rates to **`43.81%`**, require co-signers or cap approved loan principal so post-origination DTI stays below `35%`.

---

## Execution

- **Dataset:** `./data/fintech_loan_applications_2026.csv` (`800` rows × `13` variables)
- **Scikit-Learn pipeline (Python):** `./credit_risk_ml_pipeline.py` (trains `LogisticRegression`, `RandomForestClassifier`, and `GradientBoostingClassifier` and exports metrics to `./output/`)
- **Deterministic scorecard audit (PowerShell 5.1+):** `./credit_risk_audit.ps1`

```bash
python credit_risk_ml_pipeline.py
```

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\credit_risk_audit.ps1
```

**Verified Script Console Output:**

```text
=== LOGISTIC REGRESSION THRESHOLD ECONOMICS ===
 threshold  tp  fp  tn  fn  precision  recall  f1_score  credit_loss_usd  net_profit_usd
      0.50  24  12 110  14     0.6667  0.6316    0.6486         158665.0        143847.0
      0.25  31  26  96   7     0.5439  0.8158    0.6526          95030.0        174904.0
```
