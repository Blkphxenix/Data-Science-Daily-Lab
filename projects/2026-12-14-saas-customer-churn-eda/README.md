# 📊 B2B SaaS Customer Churn & Revenue Retention EDA

![Track](https://img.shields.io/badge/Track-01%20%C2%B7%20Exploratory%20Data%20Analysis-38BDF8?style=flat-square)
![Stack](https://img.shields.io/badge/Stack-Python%20%7C%20Pandas%20%7C%20Statistical%20EDA-F59E0B?style=flat-square)
![Records](https://img.shields.io/badge/Sample-n%20%3D%20600%20Accounts-10B981?style=flat-square)

## 🎯 Business Context

Subscription businesses often track top-line **Logo Churn** while overlooking **Revenue Churn (MRR at Risk)** and early-onboarding activation thresholds. This study analyzes **600 B2B SaaS customer accounts** (`$182,612.50` in Monthly Recurring Revenue) across `Starter`, `Growth`, and `Enterprise` tiers to isolate the operational drivers of customer attrition.

<div align="center">
  <img src="./assets/analysis-chart.svg" alt="B2B SaaS Customer Churn & Revenue Retention Diagnostics" width="100%" />
</div>

---

## 📈 Key Quantitative Findings

| Dimension / Segment | Sample (`n`) | Churn Rate | Strategic Interpretation |
| :--- | :---: | :---: | :--- |
| **Overall Portfolio** | `600` | **`24.17%`** (`145`) | **`$33,617.50/mo` MRR lost** (`18.41%` revenue churn vs `24.17%` logo churn). |
| **Monthly vs. Annual Billing** | `292` / `308` | **`36.64%`** vs **`12.34%`** | Monthly subscribers churn at **2.97×** the rate of annual contracts. |
| **Feature Adoption (`<45%` vs `≥45%`)** | `78` / `522` | **`57.69%`** vs **`22.65%`** | Crossing **45% feature adoption** reduces churn risk by **2.55×**. |
| **Early Onboarding (`1–6 mo` vs `25+ mo`)** | `103` / `143` | **`48.54%`** vs **`11.89%`** | **Onboarding cliff** in months 1–6 accounts for the steepest attrition drop. |
| **Plan Tier (`Starter` / `Growth` / `Enterprise`)** | `244` / `227` / `129` | `29.10%` / `25.11%` / **`13.18%`** | Enterprise accounts retain at **`86.82%`**, buffering net revenue retention. |

---

## 💡 Recommended Executive Actions

1. **90-Day Activation Playbook (`45%` Adoption Milestone):** Trigger automated CSM outreach when accounts remain below `45%` feature adoption or log `≥ 5` support tickets during their first 90 days.
2. **Annual Billing Migration Incentive:** Offer a 15% annual prepayment discount at month 3 for high-usage `Starter` and `Growth` accounts to shift cohorts from the `36.64%` monthly risk bucket to the `12.34%` annual retention tier.

---

## ⚙️ Reproducibility

- **Dataset:** `./data/saas_customers_2026.csv` (`600` rows × `9` variables)
- **Pipeline:** `./churn_eda_pipeline.py`

```bash
python churn_eda_pipeline.py
```
