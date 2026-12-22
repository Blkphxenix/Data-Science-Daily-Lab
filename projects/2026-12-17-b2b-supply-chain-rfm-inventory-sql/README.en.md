# B2B Wholesale Supply Chain Inventory & Account RFM Analytics

> **Language:** [Español](./README.md) | **English**

![Track](https://img.shields.io/badge/track-Relational%20SQL%20Analytics-E60012?style=flat)
![Stack](https://img.shields.io/badge/SQL%20%7C%20CTEs%20%26%20Window%20Functions-336791?style=flat)
![Sample](https://img.shields.io/badge/sample-545%20simulated%20orders%20%7C%2080%20accounts-181717?style=flat)

> **Data & Methodology:** This case study uses a synthetically generated 4-table relational schema to simulate multi-warehouse B2B distribution and practice SQL `CTEs`, `NTILE(4)`, `LAG()`, and `SUM() OVER` window functions. Figures reflect the simulated dataset and are not actual wholesaler records.

## Problem Context

In multi-warehouse B2B wholesale distribution, inventory stockouts not only cause immediate revenue loss from backordered units, but steadily erode repeat account retention when critical product lines fail to ship on time. This case models a normalized relational schema (`3` dimension tables and `1` fact table covering **545 orders** from `2026-06-01` to `2026-11-30`, **80 corporate accounts**, **20 SKUs**, and **4 distribution centers**) and applies analytical SQL using `CTEs`, `NTILE(4)`, `LAG()`, `RANK()`, and cumulative `SUM() OVER` windows to diagnose RFM value concentration, cohort retention, and fulfillment bottlenecks.

---

## Relational Architecture

```text
dim_warehouses (4) ──┐
dim_products (20)  ──┼──► fact_wholesale_orders (545)
dim_accounts (80)  ──┘
```

- **DDL (`./sql/01_schema_ddl.sql`):** Primary and foreign keys, `CHECK` constraints on pricing, margins, and order statuses (`Fulfilled`, `Partial_Fill`, `Backordered`), plus composite indexes on `(order_date, warehouse_id)`, `(account_id, order_date)`, and `(sku_id, stockout_flag)`.
- **RFM reference snapshot:** `2026-12-01` (`julianday('2026-12-01') - julianday(MAX(order_date))`).

---

## Quantitative Results (Simulated Scenario)

### 1. Portfolio KPIs & RFM Segmentation (`NTILE(4)`)

Across **18,407 ordered units**, **17,312** shipped (**94.05%** unit fill rate and **1,095** backordered units), generating **$2,117,701.00** in net revenue (**40.59%** gross margin) out of **$2,278,904.00** gross demand — a direct loss of **$161,203.00** from stockouts across **82 orders** (**15.05%** stockout incidence; **75.78%** fleet *OTIF*).

| RFM Segment | Accounts (`%`) | Net Revenue (`%`) | Mean Recency | Mean Frequency | Mean Monetary | Stockout Rate | `WH-SUR` Share |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`Champions`** | `17` (`21.25%`) | **`$984,580.00`** (`46.49%`) | `6.1 days` | `13.00` | `$57,916.47` | **`9.50%`** | `11.31%` |
| **`Loyal_Accounts`** | `22` (`27.50%`) | **`$725,578.00`** (`34.26%`) | `19.2 days` | `7.95` | `$32,980.82` | `15.43%` | `20.00%` |
| **`At_Risk`** | `12` (`15.00%`) | `$244,263.00` (`11.53%`) | `61.8 days` | `5.75` | `$20,355.25` | `17.39%` | `26.09%` |
| **`Hibernating`** | `29` (`36.25%`) | `$163,280.00` (`7.71%`) | `105.9 days` | `2.76` | `$5,630.34` | **`27.50%`** | **`30.00%`** |

- **`Champions`** and **`Loyal_Accounts`** (`48.75%` of accounts) generate **`80.75%`** (**`$1,710,158.00`**) of total net revenue.
- **`Hibernating`** and **`At_Risk`** accounts faced stockout rates of **`27.50%`** (**2.89×** `Champions`) and **`17.39%`**, heavily driven by higher routing exposure to `WH-SUR`.

### 2. Distribution Center & Category Performance

| Warehouse | Region | Orders | Fill Rate | Stockouts (`%`) | OTIF | Mean Lead Time | Net Revenue | Lost Revenue (`% Total`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`WH-SUR` (`Cancun South`)** | `South` | `102` | **`87.18%`** | `35` (**`34.31%`**) | **`26.47%`** | **`6.13 days`** | `$331,741.00` | **`$68,350.00`** (**`42.40%`**) |
| **`WH-CEN` (`CDMX Central`)** | `Central` | `174` | `95.05%` | `19` (`10.92%`) | `83.33%` | `3.88 days` | `$640,713.00` | `$31,479.00` (`19.53%`) |
| **`WH-OCC` (`Guadalajara West`)** | `West` | `142` | `95.38%` | `16` (`11.27%`) | `88.73%` | `3.52 days` | `$587,750.00` | `$31,258.00` (`19.39%`) |
| **`WH-NOR` (`Monterrey Hub`)** | `North` | `127` | **`96.34%`** | `12` (**`9.45%`**) | **`90.55%`** | **`2.83 days`** | `$557,497.00` | `$30,116.00` (`18.68%`) |

- **`WH-SUR`** handles only `18.72%` of order volume (`102/545`), yet accounts for **`42.40%`** (**`$68,350.00`**) of lost revenue and a stockout rate **3.63×** higher than `WH-NOR` (`34.31%` vs. `9.45%`).
- By category, **`Automation_Sensors`** (`211` orders, `$1,085,683.00` net) concentrates **`63.96%`** (**`$103,101.00`**) of lost revenue (`19.43%` stockout rate), followed by `Industrial_Hardware` (`$31,221.00`, `19.37%`), `Cold_Chain_Packaging` (`$15,502.00`, `9.62%`), and `Safety_PPE` (`$11,379.00`, `7.06%`).

### 3. SKU ABC Pareto, Cohort Retention & Monthly Trend (`LAG`)

In the cumulative ABC classification across `20` SKUs, **`10` Class A SKUs** contribute **`77.35%`** (`$1,637,958.00`) of net revenue (`6` Class B: `16.40%`; `4` Class C: `6.25%`). All **top 5 SKUs by lost revenue** belong to **Class A** and explain **`69.91%`** (`$112,695.00`) of total stockout losses:

| Rank | SKU | Category | Orders | Stockout Rate | Backorder Units | Net Revenue | Lost Revenue | ABC Class |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `1` | **`SKU-403` (`Industrial RFID Gateway Reader`)** | `Automation_Sensors` | `41` | **`31.71%`** | `120` | `$296,280.00` | **`$43,200.00`** | `A` |
| `2` | **`SKU-404` (`LoRaWAN Temp Humidity Node`)** | `Automation_Sensors` | `45` | `20.00%` | `191` | `$206,787.00` | **`$24,639.00`** | `A` |
| `3` | **`SKU-405` (`Optical Conveyor Photoeye`)** | `Automation_Sensors` | `49` | `20.41%` | `171` | `$171,856.00` | `$15,732.00` | `A` |
| `4` | **`SKU-105` (`Pneumatic Coupling Manifold`)** | `Industrial_Hardware` | `30` | `20.00%` | `99` | `$133,224.00` | `$15,444.00` | `A` |
| `5` | **`SKU-401` (`PLC Vibration Telemetry Sensor`)** | `Automation_Sensors` | `41` | `12.20%` | `48` | `$249,660.00` | `$13,680.00` | `A` |

| Month | Orders | Active Accounts | Net Revenue | MoM Change (`LAG`) | 3M Rolling Avg | Fill Rate | Lost Revenue |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `2026-06` | `72` | `37` | `$234,005.00` | `—` | `$234,005.00` | `90.38%` | `$28,790.00` |
| `2026-07` | `110` | `56` | `$360,728.00` | `+54.15%` | `$297,366.50` | `96.42%` | `$16,837.00` |
| `2026-08` | `107` | `61` | `$402,787.00` | `+11.66%` | `$332,506.67` | `93.33%` | `$37,929.00` |
| `2026-09` | `102` | `59` | `$416,519.00` | `+3.41%` | `$393,344.67` | `95.53%` | `$25,035.00` |
| `2026-10` | `79` | `46` | `$365,320.00` | **`-12.29%`** | `$394,875.33` | `93.53%` | `$23,162.00` |
| `2026-11` | `75` | `38` | `$338,342.00` | **`-7.38%`** | `$373,393.67` | `93.15%` | `$29,450.00` |

- **Cohort retention:** The `2026-06` cohort (`n=37`) retained **`54.05%`** (`20` accounts) at `M5`, whereas `2026-07` (`n=27`) dropped to **`33.33%`** (`9` accounts) at `M4` and `2026-08` (`n=16`) held **`56.25%`** (`9` accounts) at `M3`, driving the October (`-12.29%`) and November (`-7.38%`) revenue contraction.

---

## Diagnostic Visualizations

![RFM Segments and Lost Revenue by Warehouse](./plots/01_rfm_segments_and_warehouse_loss.png)

![SKU Stockout Pareto and Monthly Revenue Trend](./plots/02_sku_stockout_pareto_and_monthly_trend.png)

---

## Operational Recommendations

1. **Safety-stock rebalancing toward `WH-SUR` for `Automation_Sensors`:** Raise safety stock in `Cancun South` specifically for `SKU-403`, `SKU-404`, and `SKU-405` (with automated cross-docking from `WH-CEN` below 7 days of cover). Fixing these 3 SKUs addresses **`51.84%`** (`$83,571.00`) of total stockout losses.
2. **Targeted win-back campaign for the 12 `At_Risk` accounts (`$244,263.00` historical spend):** Guarantee priority inventory allocation from `WH-NOR`/`WH-CEN` and `OTIF >= 90%` SLAs to reactivate accounts averaging `61.8` days recency before they lapse into `Hibernating`.

---

## Execution

- **Normalized datasets:** `./data/dim_warehouses.csv`, `./data/dim_products.csv`, `./data/dim_accounts.csv`, `./data/fact_wholesale_orders_2026.csv`
- **SQL scripts:** `./sql/01_schema_ddl.sql`, `./sql/02_rfm_retention_analytics.sql`, `./sql/03_inventory_fillrate_window_analytics.sql`
- **SQLite runner (Python stdlib):** `./run_sql_analytics.py` (exports verified tables to `./output/`)

```bash
python run_sql_analytics.py
```

**Verified Script Console Output:**

```json
{
  "total_orders": 545,
  "total_accounts": 80,
  "gross_revenue": 2278904.0,
  "net_revenue": 2117701.0,
  "lost_revenue": 161203.0,
  "gross_margin_pct": 40.59,
  "fill_rate_pct": 94.05,
  "stockout_rate_pct": 15.05,
  "otif_rate_pct": 75.78
}
```
