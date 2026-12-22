# Healthcare Outpatient Revenue Cycle & Payer Mix Star Schema BI

> **Language:** [Español](./README.md) | **English**

![Track](https://img.shields.io/badge/track-Business%20Intelligence-E60012?style=flat)
![Stack](https://img.shields.io/badge/Star%20Schema%20%7C%20DAX%20%7C%20SQL-336791?style=flat)
![Audit](https://img.shields.io/badge/powershell-5.1%2B-5391FE?style=flat)
![Sample](https://img.shields.io/badge/sample-760%20simulated%20encounters%20%7C%204%20dimensions-181717?style=flat)

> **Data & Methodology:** This case study uses a synthetically generated 5-table Star Schema designed to simulate outpatient Revenue Cycle Management and practice dimensional SQL and DAX KPI engineering. Figures reflect the simulated dataset and are not actual clinical or insurer records.

## Problem Context

In multi-clinic outpatient healthcare networks, tracking gross billed charges alone masks severe cash-flow erosion driven by contractual adjustments, insurer *claim denials*, and aging accounts receivable (*Days in A/R*). This case engineers a dimensional **Star Schema** (`4` conformed dimensions and `1` encounter-grain fact table covering **760 outpatient claims** from `2026-06-01` to `2026-11-30`) paired with a **DAX** KPI library to diagnose **Net Collection Rate (`NCR`)**, *Denial Leakage*, and clinic-level operating margin across payers and service lines.

---

## Star Schema Architecture & DAX Measures

```text
dim_date (183 days)          ──┐
dim_facility (4 clinics)     ──┼──► fact_patient_encounters (760)
dim_service_line (12 CPTs)   ──┤    [Grain: 1 outpatient encounter / claim]
dim_payer (6 payers)         ──┘
```

- **Referential integrity (`0` orphan keys):** `dim_date[date_key]`, `dim_facility[facility_id]`, `dim_service_line[service_id]`, and `dim_payer[payer_id]` enforce `1:*` relationships into `fact_patient_encounters` (`./sql/01_star_schema_ddl.sql`).
- **Core DAX measures (`./dax/rcm_kpi_measures.dax`):**
  - `Net Collection Rate % = DIVIDE([Total Collected Amount], [Net Expected Revenue], 0)`
  - `Denial Leakage $ = CALCULATE(SUMX(fact_patient_encounters, [net_expected_revenue] - [collected_amount]), fact_patient_encounters[claim_status] = "Denied")`
  - `Operating Margin $ = [Contribution Margin $] - [Allocated Fixed Overhead $]`
  - Time intelligence over `dim_date[full_date]`: `Collected Amount MoM %` (`DATEADD(..., -1, MONTH)`) and `Collected Amount Rolling 3M Avg` (`DATESINPERIOD(..., -3, MONTH)`).

---

## Quantitative Results (Simulated Scenario)

### 1. Executive Network Summary (`n = 760` encounters)

Out of **$761,930.00** in gross billed charges, contractual adjustments reduced billings by **$268,336.21** (`35.22%`), leaving **$493,593.79** in net expected revenue. The network collected **$367,760.24** (**`74.51%` *Net Collection Rate***), recording **170 denied claims (`22.37%` *Denial Rate*)**, **`65.39%` *First-Pass Yield***, **`46.71` mean Days in A/R**, and **`$101,181.22`** in direct denial leakage. After deducting **$255,945.43** in direct clinical costs (`$111,814.81` contribution margin, `30.40%`) and **$63,000.00** in allocated fixed overhead (`6` months), consolidated operating margin reached **$48,814.81**.

### 2. Facility Performance (`dim_facility`)

| Facility (`facility_id`) | Encounters | Expected Net | Collected | NCR (`%`) | Denial Rate | FPY (`%`) | Days A/R | Denial Leakage | Contrib. Margin | Operating Margin |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`FAC-02` Central Specialty Hub** | `237` | `$197,433.27` | **`$160,213.81`** | `81.15%` | `16.46%` | `69.62%` | **`41.96`** | `$26,019.74` | **`$58,096.31`** | **`$37,096.31`** |
| **`FAC-01` North Metro Clinic** | `186` | `$108,093.92` | `$85,815.72` | `79.39%` | **`15.59%`** | `70.97%` | `43.23` | `$18,687.14` | `$28,831.76` | `$13,831.76` |
| **`FAC-04` West Outpatient Pavilion** | `147` | `$81,851.49` | `$66,592.61` | **`81.36%`** | `15.65%` | **`73.47%`** | `42.50` | `$11,188.15` | `$24,441.13` | `$10,641.13` |
| **`FAC-03` South Urgent & Imaging** | `190` | `$106,215.11` | **`$55,138.10`** | **`51.91%`** | **`41.58%`** | **`48.42%`** | **`59.28`** | **`$45,286.19`** | **`$445.61`** | **`-$12,754.39`** |

- **`FAC-03` (`South Urgent & Imaging`)** accounts for **`44.76%`** (`$45,286.19` / `$101,181.22`) of network-wide denial leakage, exhibits a denial rate **2.67×** higher than `FAC-01` (`41.58%` vs. `15.59%`), and operates at a net loss of **`-$12,754.39`**.

### 3. Payer Mix (`dim_payer`) & Clinical Service Lines (`dim_service_line`)

| Payer (`dim_payer`) | Class | Encounters | Gross Charges | Expected Net | Collected | NCR (`%`) | Denial Rate | Days A/R | Denial Leakage |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`PAY-01` BlueShield Commercial PPO** | `Commercial_PPO` | `185` | `$195,880.00` | `$145,015.00` | **`$123,354.30`** | `85.06%` | `12.97%` | **`31.54`** | `$17,258.32` |
| **`PAY-02` Aetna Enterprise PPO** | `Commercial_PPO` | `151` | `$159,630.00` | `$115,096.03` | `$98,924.05` | **`85.95%`** | **`10.60%`** | `34.21` | `$10,017.04` |
| **`PAY-03` CarePlus Medicare Adv** | `Medicare_Advantage` | `168` | `$169,440.00` | `$103,383.70` | `$76,104.51` | `73.61%` | `20.24%` | `45.94` | `$21,065.29` |
| **`PAY-05` MetroCare Medicaid** | `Medicaid_Managed` | `90` | `$91,260.00` | `$45,522.99` | `$28,334.91` | `62.24%` | `32.22%` | `59.01` | `$15,049.50` |
| **`PAY-04` StateHealth Medicaid** | `Medicaid_Managed` | `101` | `$86,040.00` | `$41,443.90` | `$24,729.73` | `59.67%` | `37.62%` | `63.80` | `$15,529.51` |
| **`PAY-06` Uninsured Self-Pay** | `Self_Pay` | `65` | `$59,680.00` | `$43,132.17` | `$16,312.74` | **`37.82%`** | **`44.62%`** | **`77.32`** | **`$22,261.56`** |

- **`Commercial_PPO`** plans (`44.21%` of encounter volume) deliver **`60.44%`** (`$222,278.35`) of total cash collections with `NCR > 85%`, whereas `Medicaid_Managed` drops to `59.67%–62.24%` and `Self_Pay` to `37.82%`.
- Across clinical departments (`dim_service_line`), **`Diagnostics_Imaging`** (`211` encounters) posts `64.40%` `NCR`, `31.75%` denials, and **`$55,400.30`** in leakage (**`54.75%`** of network leakage), compared against `Orthopedics` (`82.41%` `NCR`, `$46,794.56` margin), `Cardiology` (`78.18%` `NCR`, `35.54%` margin), and `Primary_Care` (`72.00%` `NCR`).
- **Prior Authorization bottleneck:** Procedures flagged `requires_prior_auth = 1` (`n = 380`) suffer a `26.32%` denial rate and concentrate **`$82,517.74` (`81.55%`)** of total leakage (vs. `$18,663.48` without prior auth). By denial reason, `Missing_Prior_Auth` accounts for `58` denied claims (`34.12%` by count) yet **`$49,868.91` (`49.29%`)** of lost dollars, followed by `Coding_Mismatch` (`68` claims, `$24,899.64`), `Eligibility_Expired` (`30`, `$17,139.93`), and `Timely_Filing` (`14`, `$9,272.74`).

### 4. Monthly Trend & Time Intelligence (`dim_date`)

| Month | Encounters | Expected Net | Collected | MoM Change | 3M Rolling Avg | NCR (`%`) | Denial Rate | Denial Leakage |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `2026-06` | `95` | `$60,026.23` | `$48,266.23` | `—` | `$48,266.23` | **`80.41%`** | **`16.84%`** | `$10,006.01` |
| `2026-07` | `123` | `$75,319.84` | `$52,403.00` | `+8.57%` | `$50,334.62` | `69.57%` | **`30.08%`** | **`$20,841.48`** |
| `2026-08` | `116` | `$69,782.52` | `$53,885.60` | `+2.83%` | `$51,518.28` | `77.22%` | `18.97%` | `$13,560.03` |
| `2026-09` | `147` | `$98,639.02` | **`$77,208.04`** | **`+43.28%`** | `$61,165.55` | `78.27%` | `24.49%` | `$20,092.26` |
| `2026-10` | `137` | `$91,991.77` | `$71,169.95` | `-7.82%` | `$67,421.20` | `77.37%` | `22.63%` | `$18,686.98` |
| `2026-11` | `142` | `$97,834.41` | `$64,827.42` | `-8.91%` | **`$71,068.47`** | **`66.26%`** | `19.72%` | `$17,994.46` |

- November's `NCR` dip (`66.26%` vs. `77.37%` in October) reflects month-end `Pending_AR` balances alongside elevated Q4 `Diagnostics_Imaging` denial pressure.

---

## Diagnostic Visualizations

![Net Collection Rate and Operating Margin by Facility](./plots/01_facility_ncr_and_operating_margin.png)

![Payer NCR Performance and Denial Leakage by Root Cause](./plots/02_payer_ncr_and_denial_leakage.png)

---

## Operational Recommendations

1. **Automated Prior Authorization hard-stop in `FAC-03` and `Diagnostics_Imaging`:** Block scheduling for `Contrast MRI Scan` (`SVC-301`) and `Multi-Slice CT Angiography` (`SVC-302`) unless an active authorization ID and real-time eligibility check are attached. Eliminating `Missing_Prior_Auth` (`$49,868.91`) and `Eligibility_Expired` (`$17,139.93`) addresses **`66.23%`** (`$67,008.84`) of total denial leakage and restores `FAC-03` (`-$12,754.39`) to positive operating margin.
2. **Point-of-service financial counseling for `Self_Pay` (`PAY-06`) and pre-submission claim scrubbing:** Require upfront partial deposits or assisted charity/Medicaid enrollment prior to high-cost procedures for `PAY-06` (`37.82%` `NCR`, `77.32` Days in A/R), and deploy automated CPT-to-ICD claim scrubbers to curb `Coding_Mismatch` (`68` claims, `$24,899.64`).

---

## Execution

- **Star Schema tables (`./data/`):** `dim_date.csv` (`183`), `dim_facility.csv` (`4`), `dim_service_line.csv` (`12`), `dim_payer.csv` (`6`), `fact_patient_encounters.csv` (`760`).
- **SQL DDL & DAX measures:** `./sql/01_star_schema_ddl.sql` and `./dax/rcm_kpi_measures.dax`.
- **Deterministic builder & auditor (PowerShell 5.1+):** `./bi_star_schema_builder.ps1` (exports verified aggregates to `./output/`).
- **Analytical Python pipeline (`pandas` + `sqlite3`):** `./run_bi_star_schema.py`.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\bi_star_schema_builder.ps1
```

```bash
python run_bi_star_schema.py
```

**Verified Script Console Output:**

```text
Star Schema BI validation passed: {'duplicate_encounter_ids': 0, 'orphan_date_keys': 0, 'orphan_facility_ids': 0, 'orphan_service_ids': 0, 'orphan_payer_ids': 0}
Global Net Collection Rate %: 74.51
Total Denial Leakage $: 101181.22
```
