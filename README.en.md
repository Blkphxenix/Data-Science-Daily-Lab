# Data Science Daily Lab

> **Language:** [Español](./README.md) | **English**

![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat)
![PowerShell](https://img.shields.io/badge/powershell-5.1%2B-5391FE?style=flat)
![SQL](https://img.shields.io/badge/SQL-SQLite%20%7C%20T--SQL-336791?style=flat)
![License](https://img.shields.io/badge/license-MIT-E60012?style=flat)

Hands-on technical practice notebook built by **Julián E. De La Cruz (`@Blkphxenix`)**, **Data Analytics & Data Science graduate (ITLA)**.

> **Methodology & Data Transparency Note:** This repository is a **structured practice lab**, not a collection of corporate client engagements. Each folder uses a controlled, seed-reproducible synthetic dataset (`545–840` rows) designed to test specific dirty-data and modeling scenarios (retry duplicates, mixed date strings, decimal-shift outliers, foreign-key integrity, and class imbalance). Every figure in the READMEs comes directly from running the validation script inside each folder (`python <script>.py`).
> - For an exploratory analysis on a **real public dataset (30,763 records)**: [`Anime-Data-Analysis`](https://github.com/Blkphxenix/Anime-Data-Analysis).
> - For an **open-source Python library with `pytest` and GitHub Actions CI**: [`xlclean`](https://github.com/Blkphxenix/xlclean).
> - For **Star Schema modeling, DAX measures, Power Query (`M`), and T-SQL**: [`PowerBI-SQL-Analytics-Lab`](https://github.com/Blkphxenix/PowerBI-SQL-Analytics-Lab).

---

## How Each Analysis Was Built & Real Pitfalls Solved

1. **Decimal-shift outliers skewing averages before imputation (`Cases 02 & 08 — ETL`):** When parsing raw order and smart-meter feeds containing mixed unit strings (`$`, `kWh`, commas) and inconsistent dates (`DD/MM/YYYY` vs `YYYY-MM-DD`), computing raw averages inflated gross totals by over `90%`. I fixed this by deduplicating primary keys first, routing malformed rows and `> 3× IQR` spikes into an auditable `quarantine_*.csv` file, and imputing missing values with country/segment medians strictly on clean *Silver* rows.
2. **Why the default `0.50` probability cutoff lost money (`Case 05 — ML`):** In `Scikit-Learn`, slicing `predict_proba()` at `0.50` looked reasonable on accuracy/precision, but approved high-principal defaults where `65%` principal loss outweighed `14%` interest margin. Sweeping thresholds against dollar P&L moved the cutoff to `t = 0.25` and cut test-set credit losses by `40%`.
3. **Fixed-overhead fan-out on `1:*` joins (`Cases 04 & 06 — SQL / BI`):** Joining monthly clinic/warehouse fixed costs directly onto transaction-grain rows duplicated fixed overhead on every transaction. I solved this by pre-aggregating at the facility/month grain inside SQL `CTEs` and asserting `0` orphan keys before running `NTILE(4)` RFM and `LAG()` MoM window queries.

---

## Sample Visual Outputs

![Bronze-to-Silver ETL Funnel and Quarantine Causes](./projects/2026-12-15-ecommerce-orders-etl-quality/plots/01_etl_funnel_and_quarantine_reasons.png)

![ROC Curves and Credit Threshold Profit Optimization](./projects/2026-12-17-fintech-credit-default-risk-ml/plots/01_roc_curves_and_threshold_profit.png)

---

## Practice Catalog (10 Completed Exercises)

| # | Date | Practice Case | Track | Tools | What Was Practiced & Verified Takeaway |
| :-: | :---: | :--- | :---: | :--- | :--- |
| **01** | `2026-12-14` | [B2B SaaS Customer Churn & Revenue Retention EDA](./projects/2026-12-14-saas-customer-churn-eda/README.en.md) | `EDA` | `Python` · `Pandas` | Cohort & billing-cycle churn analysis (`n=600`): month-to-month plans churn at nearly `3×` annual plans (`36.6%` vs `12.3%`), while `>=45%` product adoption cuts churn to `22.7%`. |
| **02** | `2026-12-15` | [E-Commerce Order & Payment Reconciliation ETL](./projects/2026-12-15-ecommerce-orders-etl-quality/README.en.md) | `ETL` | `Python` · `Pandas` | *Bronze → Silver* sanitization (`780` raw rows): stripped `30` duplicates, normalized ISO dates/country codes, and quarantined `114` broken or `3× IQR` outlier records. |
| **03** | `2026-12-16` | [Hybrid Server Fleet Telemetry & ITSM SLA Diagnostics](./projects/2026-12-16-hybrid-server-telemetry-itsm-sla/README.en.md) | `IT` | `PowerShell` · `Python` | ITSM incident & network latency audit (`650` events across `16` hosts): isolated SLA breaches driven by unpatched nodes (`78.5%` breach rate) and WAN packet loss in `onprem-dc2`. |
| **04** | `2026-12-17` | [B2B Wholesale Supply Chain Inventory & Account RFM Analytics](./projects/2026-12-17-b2b-supply-chain-rfm-inventory-sql/README.en.md) | `SQL` | `SQL` · `Python` | 4-table relational model (`545` orders): customer RFM scoring via `NTILE(4)`, cumulative SKU ABC Pareto via `SUM() OVER`, and monthly trends via `LAG()`. |
| **05** | `2026-12-17` | [FinTech Credit Default Risk Scoring & Threshold Optimization ML](./projects/2026-12-17-fintech-credit-default-risk-ml/README.en.md) | `ML` | `Scikit-Learn` · `PowerShell` | Benchmarked `LogisticRegression` (`0.859 ROC-AUC`) against tree models (`n=800`) and calibrated the probability cutoff (`t=0.25`) against dollar credit loss vs interest margin. |
| **06** | `2026-12-18` | [Healthcare Outpatient Revenue Cycle & Payer Mix Star Schema BI](./projects/2026-12-18-healthcare-rcm-star-schema-bi/README.en.md) | `BI` | `Star Schema` · `DAX` · `SQL` | 5-table Star Schema (`760` outpatient claims) and DAX KPI definitions auditing Net Collection Rate (`74.5%`) and missing prior-authorization denials. |
| **07** | `2026-12-19` | [EdTech Cohort Completion & Early Engagement EDA](./projects/2026-12-19-edtech-cohort-completion-eda/README.en.md) | `EDA` | `Python` · `Pandas` | Quarterly cohort & study-modality breakdown (`n=720`): measured how 14-day onboarding activity (`>=4` sessions) impacts course completion and tuition refunds. |
| **08** | `2026-12-20` | [Smart-Grid Commercial Energy Metering & Tariff Billing ETL](./projects/2026-12-20-smart-grid-metering-etl-quality/README.en.md) | `ETL` | `Python` · `Pandas` | AMI meter reading cleanup (`840` rows): parsed embedded unit strings (`kWh`/`$`), dropped `40` gateway retries, and imputed missing power-factor values by tier median. |
| **09** | `2026-12-21` | [Active Directory, VPN & Bastion Auth Log Anomaly Audit](./projects/2026-12-21-ad-vpn-auth-log-anomaly-audit/README.en.md) | `IT` | `PowerShell` · `Python` | Authentication log audit (`760` events): flagged legacy MFA bypasses, brute-force bursts, impossible-travel logins (`>850 km/h`), and privileged SLA delays. |
| **10** | `2026-12-22` | [Hospitality Revenue Management, Channel Net Yield & Guest RFM Analytics](./projects/2026-12-22-hospitality-revpar-channel-rfm-sql/README.en.md) | `SQL` | `SQL` · `Python` | 4-table relational model (`720` bookings): guest RFM scoring via `NTILE(4)`, monthly trends via `LAG()`, and Pareto isolation of OTA commission and cancellation leakage (`76.06%` of lost revenue). |

---

## Local Execution

```bash
git clone https://github.com/Blkphxenix/Data-Science-Daily-Lab.git
cd Data-Science-Daily-Lab
pip install -r requirements.txt

# Example: run and regenerate verified metrics & plots for Case 02 (ETL)
python projects/2026-12-15-ecommerce-orders-etl-quality/etl_quality_pipeline.py
```

---

## License

Distributed under the [MIT](./LICENSE) License.
