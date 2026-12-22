# E-Commerce Order & Payment Reconciliation ETL

> **Language:** [Español](./README.md) | **English**

![Track](https://img.shields.io/badge/track-ETL%20%26%20Data%20Quality-E60012?style=flat)
![Stack](https://img.shields.io/badge/python-Pandas-3776AB?style=flat)
![Sample](https://img.shields.io/badge/sample-780%20synthetic%20raw%20orders-181717?style=flat)

> **Data & Methodology:** This case study uses a synthetically generated dataset seeded with dirty-data anomalies (duplicates, mixed dates, decimal-shift outliers) to practice *Bronze → Silver* ETL sanitization in Python/Pandas. Figures reflect the simulated scenario and are not actual e-commerce company records.

## Problem Context

Multi-channel e-commerce integrations (`Web`, `Mobile App`, `Marketplace`) routinely ingest duplicate order IDs, heterogeneous date strings, mixed currency symbols, and extreme outliers that distort financial reconciliation. This automated pipeline audits **780 raw order records** across five markets (`CL`, `MX`, `US`, `AR`, `CO`) to quarantine structural anomalies and produce an audit-ready *Silver* table.

---

## Quantitative Results (Simulated ETL Scenario)

| Quality Dimension / Metric | Before (Raw Bronze) | After (Clean Silver) | Impact / Applied Rule |
| :--- | :---: | :---: | :--- |
| **Record Volume** | `780` rows | **`636` orders** | **`30`** exact/retry duplicates dropped + **`114`** rows quarantined (`84.80%` retention on unique IDs). |
| **Gross Reconciliation (`USD`)** | `$431,123.24` (unfiltered) | **`$194,982.71`** | Isolated **`$210,121.56`** in phantom revenue from `14` extreme outliers (`> $1,032.61`, `3× IQR`). |
| **Net Reconciliation (`USD`)** | Non-reconcilable | **`$184,392.23`** | `$10,590.48` in discounts (`5.43%`), **`$289.92`** average net ticket, and **`5.69` days** mean delivery. |
| **Dates & String Hygiene** | `196` non-ISO dates · `210` unstandardized countries | **`0` format defects** | `186` dates normalized to `YYYY-MM-DD`, `202` countries to ISO-2, `127` channels and `144` statuses standardized. |
| **Controlled Imputation** | `24` channels · `31` discounts · `51` shipping nulls | **`0` nulls in Silver** | Mode imputation on channel (`24`), `$0.00` on discount (`31`), and country-level median on `shipping_days` (`47` unique). |
| **Quarantined Records** | Mixed into reporting layer | **`114` isolated** | `21` null amounts, `20` out-of-range shipping (`<0` or `>60d`), `18` invalid dates, `17` malformed emails, `14` outliers, `13` amounts `<=0`, `9` discounts `> gross`, `7` discounts `<0`. |

---

## Diagnostic Visualizations

![Bronze-to-Silver ETL Funnel and Quarantine Causes](./plots/01_etl_funnel_and_quarantine_reasons.png)

![Reconciled Net Revenue by Country and Channel](./plots/02_silver_revenue_by_country_channel.png)

---

## Operational Recommendations

1. **Upstream validation for decimal-shift errors and invalid discounts:** Enforce strict checkout and webhook schema guards rejecting orders with `gross_amount_usd <= 0`, `discount_usd > gross_amount_usd`, or scale jumps above the `3× IQR` fence (`$1,032.61`), preventing preliminary revenue inflation exceeding **121%**.
2. **Idempotent `order_id` ingestion and ISO schema enforcement:** Apply `TRIM()` and `UNIQUE` constraints on `order_id` prior to *Bronze -> Silver* loading, requiring `ISO-8601` dates (`YYYY-MM-DD`) and `ISO-3166-1 alpha-2` country codes from `Marketplace` connectors.

---

## Execution

- **Raw dataset:** `./data/raw_ecommerce_orders_2026.csv` (`780` rows × `10` variables)
- **ETL script:** `./etl_quality_pipeline.py` (exports `./output/clean_orders_2026.csv` and `./output/quarantine_orders_2026.csv`)

```bash
python etl_quality_pipeline.py
```

**Verified Script Console Output:**

```text
=== ETL & DATA QUALITY AUDIT ===
  raw_rows: 780
  duplicates_removed: 30
  unique_orders_evaluated: 750
  silver_clean_rows: 636
  quarantined_rows: 114
  tukey_3x_iqr_upper_fence_usd: 1031.90

=== SILVER FINANCIAL RECONCILIATION ===
  gross_revenue_usd: 194,982.71
  discount_total_usd: 10,590.48
  net_revenue_usd: 184,392.23
```
