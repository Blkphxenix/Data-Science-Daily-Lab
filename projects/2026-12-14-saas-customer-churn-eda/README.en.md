# B2B SaaS Customer Churn & Revenue Retention EDA

> **Language:** [Español](./README.md) | **English**

![Track](https://img.shields.io/badge/track-EDA-E60012?style=flat)
![Stack](https://img.shields.io/badge/python-Pandas-3776AB?style=flat)
![Sample](https://img.shields.io/badge/sample-600%20simulated%20accounts-181717?style=flat)

> **Data & Methodology:** This case study uses a synthetically generated dataset designed to simulate a realistic B2B SaaS retention scenario in a controlled environment for practicing EDA in Python/Pandas. Figures and conclusions reflect the reproducible simulation and are not presented as actual business records.

## Problem Context

In B2B subscription models, tracking account cancellations alone (*Logo Churn*) obscures the true impact on Monthly Recurring Revenue (**MRR at risk**) and early product activation thresholds. This study examines **600 SaaS accounts** (`$182,612.50/month` in total MRR) across `Starter`, `Growth`, and `Enterprise` plans to isolate the operational drivers behind customer attrition.

---

## Quantitative Results (Simulated Scenario)

| Dimension / Segment | Sample (`n`) | Churn Rate | Analytical Takeaway |
| :--- | :---: | :---: | :--- |
| **Total Portfolio** | `600` | **`24.17%`** (`145`) | **`$33,617.50/month` in lost MRR** (`18.41%` revenue churn). |
| **Monthly vs. Annual Billing** | `292` / `308` | **`36.64%`** vs **`12.34%`** | Month-to-month contracts cancel at **2.97×** the annual rate. |
| **Feature Adoption (`<45%` vs `>=45%`)** | `78` / `522` | **`57.69%`** vs **`22.65%`** | Crossing the **45% adoption threshold** cuts churn risk by **2.55×**. |
| **Account Tenure (`1–6m` vs `25m+`)** | `103` / `143` | **`48.54%`** vs **`11.89%`** | Peak attrition is concentrated within the first 6 months of onboarding. |
| **Plan Tier (`Starter` / `Growth` / `Enterprise`)** | `244` / `227` / `129` | `29.10%` / `25.11%` / **`13.18%`** | `Enterprise` retains **`86.82%`**, stabilizing net portfolio MRR. |

---

## Diagnostic Visualizations

![Churn by Contract Type and Tenure](./plots/01_contract_and_tenure_churn.png)

![Feature Adoption Threshold and MRR Exposure](./plots/02_adoption_threshold_and_mrr.png)

---

## Operational Recommendations

1. **Early activation alert (`< 45%` adoption within first 90 days):** Trigger guided onboarding when an account stays below `45%` feature adoption or logs `>= 5` support tickets during its first quarter.
2. **Monthly-to-annual migration incentives:** Offer annual billing incentives starting in month 3 for active `Starter` and `Growth` accounts to shift them from the high-risk monthly cohort (`36.64%`) toward annual retention levels (`12.34%`).

---

## Execution

- **Dataset:** `./data/saas_customers_2026.csv` (`600` rows × `9` variables)
- **Script:** `./churn_eda_pipeline.py`

```bash
python churn_eda_pipeline.py
```

**Verified Script Console Output:**

```text
=== EXECUTIVE KPI SUMMARY ===
  total_accounts: 600
  churned_accounts: 145
  logo_churn_pct: 24.17
  total_mrr_usd: 182612.5
  mrr_at_risk_usd: 33617.5
  revenue_churn_pct: 18.41
```
