# Data Science Daily Lab

> **Language:** [Español](./README.md) | **English**

![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat)
![PowerShell](https://img.shields.io/badge/powershell-5.1%2B-5391FE?style=flat)
![License](https://img.shields.io/badge/license-MIT-E60012?style=flat)
![Focus](https://img.shields.io/badge/focus-EDA%20%7C%20ETL%20%7C%20IT%20%7C%20SQL%20%7C%20ML%20%7C%20BI-181717?style=flat)

Continuous repository of practical **Data Science, IT Operations, Analytical SQL, ETL, and Business Intelligence** case studies developed by **Julián E. De La Cruz (`@Blkphxenix`)**.

Projects rotate systematically across six technical tracks:

1. **Exploratory Data Analysis (EDA)** — Statistical distributions, cohort retention, and correlation diagnostics (`Python`, `Pandas`, `Seaborn`).
2. **Automated ETL & Data Quality** — Programmatic data sanitization, schema validation, and anomaly quarantine on transactional feeds.
3. **IT Operations, Infrastructure & Systems** — SysAdmin automation (`PowerShell`, `Python`), server and network telemetry, security/auth log auditing, and ITSM metrics (`SLA`, `MTTR`, incident management).
4. **Relational SQL Analytics** — Normalized relational schemas, `CTEs`, *Window Functions*, RFM segmentation, and operational KPIs.
5. **Applied Machine Learning** — Classification, regression, clustering, and threshold calibration tied to business economics.
6. **Business Intelligence & Star Schema** — Dimensional *Star Schema* modeling and `DAX` KPI engineering.

---

## Project Catalog

| # | Date | Case Study | Track | Stack | Key Quantitative Finding |
| :-: | :---: | :--- | :--- | :--- | :--- |
| **01** | `2026-12-14` | [B2B SaaS Customer Churn & Revenue Retention EDA](./projects/2026-12-14-saas-customer-churn-eda/README.en.md) | `EDA` | `Python` · `Pandas` | Monthly billing exhibits **36.64%** churn (**2.97×** annual); crossing **45%** feature adoption cuts churn from **57.69%** to **22.65%**. |
| **02** | `2026-12-15` | [E-Commerce Order & Payment Reconciliation ETL](./projects/2026-12-15-ecommerce-orders-etl-quality/README.en.md) | `ETL` | `Python` · `Pandas` | Out of **780** raw rows, removed **30** duplicates and quarantined **114** anomalies; isolating **14** outliers prevented **$210,121.56** in phantom revenue (`$184,392.23` reconciled net). |
| **03** | `2026-12-16` | [Hybrid Server Fleet Telemetry & ITSM SLA Diagnostics](./projects/2026-12-16-hybrid-server-telemetry-itsm-sla/README.en.md) | `IT` | `PowerShell` · `Python` | `Outdated_Critical` nodes suffer a **78.52%** SLA breach rate (**17.72×** vs. `Compliant`); `onprem-dc2` averages **92.59 ms** latency and **52.13%** SLA breaches. |
| **04** | `2026-12-17` | [B2B Wholesale Supply Chain Inventory & Account RFM Analytics](./projects/2026-12-17-b2b-supply-chain-rfm-inventory-sql/README.en.md) | `SQL` | `SQL` · `Python` | `Champions` + `Loyal` (`48.75%`) drive **80.75%** (`$1,710,158.00`) of net revenue; `WH-SUR` accounts for **42.40%** (`$68,350.00`) of lost revenue and a **34.31%** stockout rate. |
| **05** | `2026-12-17` | [FinTech Credit Default Risk Scoring & Threshold Optimization ML](./projects/2026-12-17-fintech-credit-default-risk-ml/README.en.md) | `ML` | `Python` · `Scikit-Learn` · `PowerShell` | Logistic Regression reaches **0.8589** `ROC-AUC` (`0.7682` `PR-AUC`); calibrating threshold to **t=0.25** lifts *Recall* to **81.58%** and cuts credit loss by **40.11%** (`$158,665` → `$95,030`), maximizing net profit at **$174,904.00**. |
| **06** | `2026-12-18` | [Healthcare Outpatient Revenue Cycle & Payer Mix Star Schema BI](./projects/2026-12-18-healthcare-rcm-star-schema-bi/README.en.md) | `BI` | `Star Schema` · `DAX` · `SQL` · `Python` | **74.51%** *Net Collection Rate* (`$101,181.22` denial leakage); `FAC-03` drives **`44.76%`** of leakage (`51.91%` NCR, `-$12,754.39` operating margin) while `Missing_Prior_Auth` explains **`49.29%`** (`$49,868.91`) of denied dollars. |
| **07** | `2026-12-19` | [EdTech Cohort Completion & Early Engagement EDA](./projects/2026-12-19-edtech-cohort-completion-eda/README.en.md) | `EDA` | `Python` · `Pandas` | **`50.00%`** completion (`360/720`) and **`$50,292.00`** in refunds (`10.20%` of gross tuition); reaching **`>=4`** sessions in 14 days boosts graduation **5.34×** (`69.87%` vs `13.10%`), while `<4` sessions drive **`73.08%`** of refund volume. |
| **08** | `2026-12-20` | [Smart-Grid Commercial Energy Metering & Tariff Billing ETL](./projects/2026-12-20-smart-grid-metering-etl-quality/README.en.md) | `ETL` | `Python` · `Pandas` | Out of **840** raw readings, purged **40** retry duplicates and quarantined **141** anomalies (**`659`** in *Silver*, `82.38%` retention); isolating **16** outliers (`>9,421.66 kWh`) prevented **`$137,143.87`** in phantom billing (**`$194,915.91`** reconciled net). |
| **09** | `2026-12-21` | [Active Directory, VPN & Bastion Auth Log Anomaly Audit](./projects/2026-12-21-ad-vpn-auth-log-anomaly-audit/README.en.md) | `IT` | `PowerShell` · `Python` | Across **760** SIEM events, **`Bypassed_Legacy`** elevates compromise rate **19.75×** (`30.61%` vs `1.55%` `Verified`); `Cloud_Hosting` + `Anonymizer_VPN` (`22.50%`) concentrate **`91.58%`** of compromises, and `Privileged_Admin` breaches its `15 min` SLA **`54.66%`** of the time. |

---

## Local Setup

```bash
git clone https://github.com/Blkphxenix/Data-Science-Daily-Lab.git
cd Data-Science-Daily-Lab
pip install -r requirements.txt
```

Every case study under [`projects/`](./projects/) is self-contained and includes reproducible datasets, validation scripts, and diagnostic plots.

---

## License

Distributed under the [MIT](./LICENSE) License.
