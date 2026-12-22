# Hospitality Revenue Management, Channel Net Yield & Guest RFM Analytics

> **Language:** [Español](./README.md) | **English**

![Track](https://img.shields.io/badge/track-Relational%20SQL%20Analytics-E60012?style=flat)
![Stack](https://img.shields.io/badge/SQL%20%7C%20CTEs%20%26%20Window%20Functions-336791?style=flat)
![Sample](https://img.shields.io/badge/sample-720%20simulated%20bookings%20%7C%205%20properties-181717?style=flat)

> **Data & Methodology:** This case study uses a synthetically generated 4-table relational schema designed to simulate multi-channel hotel bookings and practice analytical SQL (`CTEs`, `NTILE(4)`, `LAG()`, `SUM() OVER`). Figures reflect the simulated scenario and are not actual hotel chain records.

## Problem Context

In multi-property hospitality operations, tracking gross booked room revenue masks two major margin drains: late cancellations under flexible OTA policies and `18%–21%` third-party commissions on completed stays. This case models a normalized relational schema (`3` dimension tables and `1` fact table covering **720 reservations** from `2026-06-01` to `2026-11-30`, **120 guest/corporate accounts**, **5 properties** totaling `850` rooms, and **5 distribution channels**) and runs analytical SQL using `CTEs`, `NTILE(4)`, `RANK()`, `LAG()`, and cumulative `SUM() OVER` windows to diagnose channel net yield, guest RFM concentration, and property-channel leakage hotspots.

---

## Relational Architecture

```text
dim_properties (5) ──┐
dim_channels (5)   ──┼──► fact_reservations (720)
dim_guests (120)   ──┘
```

- **DDL (`./sql/01_schema_ddl.sql`):** Primary and foreign keys (`0` orphan rows verified via `PRAGMA foreign_key_check`), `CHECK` constraints on rates, commissions, and reservation statuses (`Checked_Out`, `Cancelled`, `No_Show`), plus composite indexes on `(checkin_date, property_id)`, `(guest_id, checkin_date)`, and `(channel_id, reservation_status)`.
- **RFM reference snapshot:** `2026-12-01` (`julianday('2026-12-01') - julianday(MAX(checkin_date))` across `Checked_Out` stays).

---

## Quantitative Results (Simulated Scenario)

### 1. Portfolio KPIs & Guest RFM Segmentation (`NTILE(4)`)

Across **720 reservations** (**$450,264.94** gross booked demand), **578 stays** checked out (**2,129** realized room nights), while **113 cancellations** and **29 no-shows** produced a **19.72%** combined cancellation rate. Realized room revenue reached **$346,379.30** plus **$54,483.22** in ancillary spend, minus **$36,865.35** in commissions for **$363,997.17** in net revenue (**80.84%** net capture vs. gross booked; **8.14** mean guest NPS). Total revenue leakage (cancellations of **$103,885.64** + commissions) reached **$140,750.99**.

| RFM Segment | Guests (`%`) | Net Revenue (`%`) | Mean Recency | Mean Stays | Mean Monetary | Cancel Rate | OTA Share |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`Loyal_Guests`** | `34` (`28.33%`) | **`$127,190.17`** (`34.94%`) | `25.9 days` | `6.56` | `$3,740.89` | `18.32%` | `35.16%` |
| **`Champions`** | `22` (`18.33%`) | **`$123,452.46`** (`33.92%`) | `8.9 days` | `7.82` | `$5,611.48` | `20.00%` | `42.79%` |
| **`At_Risk`** | `20` (`16.67%`) | `$68,278.86` (`18.76%`) | `89.7 days` | `4.35` | `$3,413.94` | `15.53%` | **`59.22%`** |
| **`Hibernating`** | `44` (`36.67%`) | `$45,075.68` (`12.38%`) | `102.8 days` | `2.18` | `$1,024.45` | **`25.58%`** | `53.49%` |

- **`Loyal_Guests`** and **`Champions`** (`46.67%` of accounts) contribute **`68.86%`** (**`$250,642.63`**) of total net revenue.
- **`At_Risk`** and **`Hibernating`** accounts carry the heaviest OTA dependency (**`59.22%`** and **`53.49%`** of bookings), with **`Hibernating`** exhibiting the highest cancellation rate (**`25.58%`**).

### 2. Channel Net Yield & Property Performance

| Channel | Group | Comm. Rate | Bookings | Cancel Rate | Net Capture vs. Booked | Net Revenue (`%`) | Lost Cancel Rev (`%`) | Mean NPS |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`CH-WEB` (`Direct Web & App`)** | `Direct` | `2.50%` | `164` | `10.98%` | **`102.70%`** | **`$98,961.79`** (`27.19%`) | `$10,032.33` (`9.66%`) | `8.63` |
| **`CH-OTA1` (`Booking.com OTA`)** | `OTA` | `18.00%` | `200` | `29.00%` | `68.01%` | `$94,041.78` (`25.84%`) | **`$41,575.73`** (`40.02%`) | `7.65` |
| **`CH-CORP` (`Corporate Contract`)** | `B2B_Direct` | `0.00%` | `151` | **`7.95%`** | **`105.95%`** | `$68,587.22` (`18.84%`) | `$4,714.63` (`4.54%`) | **`8.65`** |
| **`CH-OTA2` (`Expedia Group OTA`)** | `OTA` | `21.00%` | `118` | **`33.05%`** | **`57.64%`** | `$54,451.66` (`14.96%`) | **`$37,439.53`** (`36.04%`) | `7.62` |
| **`CH-GDS` (`Travel Agency GDS`)** | `Agency` | `11.50%` | `87` | `17.24%` | `84.99%` | `$47,954.72` (`13.17%`) | `$10,123.42` (`9.74%`) | `7.68` |

- Direct channels (`CH-WEB` and `CH-CORP`) exceed `100%` net capture over booked room value due to ancillary revenue and low cancellations (`7.95%–10.98%`), whereas **`CH-OTA2`** captures just **`57.64%`** and **`CH-OTA1`** **`68.01%`**. Together, both OTAs drive **`76.06%`** (`$79,015.26`) of lost cancellation revenue and **`79.70%`** (`$29,382.87`) of total commissions.

| Rank | Property | Region | Bookings | Cancel Rate | Realized Nights | Realized ADR | Net Revenue | Total Leakage (`%`) | OTA Share |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `1` | **`PROP-CUN` (`Cancun Coral Resort`)** | `South` | `185` | **`29.19%`** | `673` | `$237.01` | **`$171,325.92`** | **`62.70%`** (`$88,256.43`) | **`64.32%`** |
| `2` | **`PROP-GDL` (`Guadalajara Suites`)** | `West` | `131` | `21.37%` | `634` | `$113.74` | `$73,293.19` | `18.47%` (`$26,000.26`) | `38.93%` |
| `3` | **`PROP-CDX` (`CDMX Reforma Business`)** | `Central` | `185` | `14.05%` | `419` | `$149.60` | `$65,970.80` | `10.98%` (`$15,447.52`) | `37.84%` |
| `4` | **`PROP-MTY` (`Monterrey Industrial Hub`)** | `North` | `112` | **`8.93%`** | `287` | `$139.07` | `$41,516.82` | `4.07%` (`$5,725.47`) | `30.36%` |
| `5` | **`PROP-AIR` (`AICM Airport Transit`)** | `Central` | `107` | `22.43%` | `116` | `$104.89` | `$11,890.44` | `3.78%` (`$5,321.31`) | `41.12%` |

### 3. Property × Channel Leakage Pareto, Lead-Time Risk & Monthly Trend (`LAG`)

- **Leakage Pareto (`SUM() OVER`):** Just the top 2 pairs (`PROP-CUN | CH-OTA2` at `$36,591.97` leakage and `38.46%` cancellation; `PROP-CUN | CH-OTA1` at `$35,869.21` and `35.82%` cancellation) account for **`51.48%`** (`$72,461.18`) of total portfolio leakage. The **top 6 pairs** (all Class `A`) explain **`75.73%`** (`$106,594.10`).
- **Lead-time cancellation risk:** Bookings placed `>= 30 days` ahead (`n=159`, `63.52%` OTA) cancel at **`28.93%`** (`$39,832.39` lost), compared with **`18.37%`** for `8–29 days` (`n=294`) and **`15.73%`** for `0–7 days` (`n=267`).
- **Cohort retention:** The `2026-06` cohort (`n=51`) retained **`37.25%`** (`19` guests) at `M5`, `2026-07` (`n=32`) retained **`40.63%`** (`13`) at `M4`, and `2026-08` (`n=37`) retained **`45.95%`** (`17`) at `M3`.

| Month | Bookings | Completed Stays | Active Guests | Net Revenue | MoM Change (`LAG`) | 3M Rolling Avg | Cancel Rate | Lost Cancel Rev |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `2026-06` | `79` | `75` | `51` | `$48,265.30` | `—` | `$48,265.30` | `5.06%` | `$650.29` |
| `2026-07` | `93` | `74` | `50` | `$50,422.29` | `+4.47%` | `$49,343.79` | `20.43%` | `$11,902.95` |
| `2026-08` | `158` | `131` | `81` | **`$87,322.48`** | `+73.18%` | `$62,003.36` | `17.09%` | `$23,799.09` |
| `2026-09` | `142` | `106` | `58` | `$63,288.56` | **`-27.52%`** | `$67,011.11` | **`25.35%`** | `$31,140.53` |
| `2026-10` | `135` | `101` | `54` | `$57,711.62` | `-8.81%` | `$69,440.89` | `25.19%` | `$23,376.77` |
| `2026-11` | `113` | `91` | `49` | `$56,986.92` | `-1.26%` | `$59,329.03` | `19.47%` | `$13,016.01` |

---

## Diagnostic Visualizations

![Guest RFM Segments and Channel Revenue Leakage](./plots/01_rfm_segments_and_channel_yield.png)

![Property-Channel Leakage Pareto and Monthly Net Revenue Trend](./plots/02_property_leakage_pareto_and_monthly_trend.png)

---

## Operational Recommendations

1. **Tighten free-cancellation windows at `PROP-CUN` for `30+ day` OTA bookings:** Require a non-refundable 1-night deposit on `30+ day` lead-time reservations through `CH-OTA1` and `CH-OTA2` at `Cancun Coral Resort`, which together generate **`51.48%`** (`$72,461.18`) of total portfolio leakage.
2. **Shift high-OTA `At_Risk` and `Champions` accounts toward `CH-WEB` direct perks:** Offer direct-channel ancillary credits or late-checkout incentives (`CH-WEB` already delivers `8.63` NPS and `102.70%` net capture) to convert the `59.22%` OTA share among `At_Risk` guests and curb `18%–21%` commission drag.

---

## Execution

- **Normalized datasets:** `./data/dim_properties.csv`, `./data/dim_channels.csv`, `./data/dim_guests.csv`, `./data/fact_reservations_2026.csv`
- **SQL scripts:** `./sql/01_schema_ddl.sql`, `./sql/02_guest_rfm_and_cohort_retention.sql`, `./sql/03_channel_yield_and_property_inventory.sql`
- **Deterministic generator & SQLite runner:** `./generate_data.py`, `./run_sql_analytics.py` (exports verified tables under `./output/`)

```bash
python run_sql_analytics.py
```

**Verified Script Console Output:**

```json
{
  "total_bookings": 720,
  "completed_stays": 578,
  "cancellation_rate_pct": 19.72,
  "booked_gross_revenue": 450264.94,
  "commission_cost": 36865.35,
  "net_revenue": 363997.17,
  "total_leakage_usd": 140750.99,
  "net_capture_vs_booked_pct": 80.84
}
```
