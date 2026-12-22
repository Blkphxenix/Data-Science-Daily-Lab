# Smart-Grid Commercial Energy Metering & Tariff Billing ETL

> **Language:** [Español](./README.md) | **English**

![Track](https://img.shields.io/badge/track-ETL%20%26%20Data%20Quality-E60012?style=flat)
![Stack](https://img.shields.io/badge/python-Pandas-3776AB?style=flat)
![Sample](https://img.shields.io/badge/sample-840%20synthetic%20readings-181717?style=flat)

> **Data & Methodology:** This case study uses synthetically generated AMI smart-meter readings seeded with dirty-data edge cases (gateway retries, unit strings, multiplier spikes) to practice *Bronze → Silver* ETL sanitization in Python/Pandas. Figures reflect the simulated dataset and are not actual utility billing records.

## Problem Context

Smart-grid *Advanced Metering Infrastructure* (AMI) gateways continuously stream interval readings that often introduce retry duplicates, mixed date formats, embedded unit strings (`kWh`, `$`), unstandardized meter IDs, and extreme spikes caused by firmware multiplier glitches. This automated ETL pipeline audits **840 raw meter readings** across commercial, industrial, and municipal accounts in four grid zones (`North`, `Center`, `South`, `East`) to isolate corrupt records in quarantine and deliver a billing-grade *Silver* dataset.

---

## Quantitative Results (Simulated ETL Scenario)

| Quality Dimension / Metric | Before (Raw Bronze) | After (Clean Silver) | Impact / Applied Rule |
| :--- | :---: | :---: | :--- |
| **Record Volume** | `840` rows | **`659` readings** | **`40`** retry duplicates removed + **`141`** records isolated in quarantine (`82.38%` retention on `800` unique IDs). |
| **Energy Reconciliation (`kWh`)** | `2,585,492.41` (unfiltered) | **`1,375,185.07 kWh`** | Filtered **`16`** extreme multiplier outliers (`> 9,421.66 kWh`, `3× IQR` fence) and `34` null or `<= 0` readings. |
| **Gross & Net Billing (`USD`)** | `$382,850.06` (inflated gross) | **`$199,343.80` gross · `$194,915.91` net** | Prevented **`$137,143.87`** in phantom outlier charges (`92.06%` Bronze overstatement); `$4,427.89` in credits (`2.22%`), **`$295.78`** mean net bill. |
| **Schema Standardization** | `195` non-ISO dates · `256` unit/currency strings | **`0` format defects** | `195` dates to `YYYY-MM-DD`, `193` regions, `160` tiers, `124` statuses, `121` `MTR-XXXXX` codes, and `256` strings stripped of `kWh`/`$`/`,`. |
| **Controlled Imputation** | `26` tiers · `34` credits · `46` PF nulls | **`0` nulls in Silver** | Mode (`Commercial`) on customer tier (`26`), `$0.00` on credit (`34`), and tier-level valid median on `power_factor` (`46`). |
| **Quarantined Records** | Mixed into operational billing | **`141` isolated** | `20` null `kWh`, `18` invalid dates, `18` `power_factor` outside `[0.55, 1.00]`, `16` outliers `> 3× IQR`, `14` `kWh <= 0`, `14` invalid meters, `10` unknown regions, `14` null/invalid charges, `17` negative or `> gross` credits. |
| **Silver Operational Profile** | Unreliable visibility | **`0.917` mean PF · `76` alerts (<0.85)** | `Industrial` (`24.58%` of readings) drives **`48.29%`** (`$94,134.07`) of net billing at `0.857` mean PF; `North` leads billing (`$63,567.05`, `444.44 MWh`, `15.58%` low PF). |

---

## Diagnostic Visualizations

![Bronze-to-Silver AMI ETL Funnel and Quarantine Causes](./plots/01_etl_funnel_and_quarantine_reasons.png)

![Reconciled Net Energy Billing by Grid Region and Customer Tier](./plots/02_silver_energy_billing_by_region_tier.png)

---

## Operational Recommendations

1. **AMI collector gate for anomalous multipliers (`> 9,421.66 kWh`) and `kWh <= 0`:** Enforce automated *Bronze* ingestion rules quarantining readings above `3× IQR` or showing negative register rollover prior to pre-invoice generation, preventing **`$137,143.87`** in phantom billing exposure.
2. **Idempotent `reading_id` ingestion and reactive power remediation in `North` / `Industrial`:** Enforce `TRIM()` + unique key constraints on `reading_id` to absorb gateway retries (`4.76%` of raw feed) and prioritize capacitor-bank audits across `Industrial` accounts (`0.857` mean PF) and the `North` zone (`15.58%` of readings below `0.85` PF).

---

## Execution

- **Raw dataset:** `./data/raw_smart_meter_readings_2026.csv` (`840` rows × `10` variables)
- **ETL script:** `./etl_smart_grid_pipeline.py` (exports `./output/clean_smart_meter_readings_2026.csv` and `./output/quarantine_smart_meter_readings_2026.csv`)

```bash
python etl_smart_grid_pipeline.py
```

**Verified Script Console Output:**

```text
=== SMART-GRID ETL & DATA QUALITY AUDIT ===
  raw_rows: 840
  duplicates_removed: 40
  silver_clean_rows: 659
  quarantined_rows: 141
  tukey_3x_iqr_kwh_upper_fence: 9421.66
  silver_net_usd: 194,915.91
```
