# EdTech Cohort Completion & Early Engagement EDA

> **Language:** [Español](./README.md) | **English**

![Track](https://img.shields.io/badge/track-EDA-E60012?style=flat)
![Stack](https://img.shields.io/badge/python-Pandas-3776AB?style=flat)
![Sample](https://img.shields.io/badge/sample-720%20simulated%20learners-181717?style=flat)

> **Data & Methodology:** This case study uses a synthetically generated EdTech cohort dataset designed to simulate onboarding activation, course completion, and refund patterns in Python/Pandas. Figures reflect the simulated scenario and are not actual student records.

## Problem Context

In cohort-based EdTech platforms, tracking aggregate course completion alone masks progressive quarterly attrition, delivery-format divergence, and tuition refund concentration among learners who stall during early onboarding. This exploratory analysis evaluates **720 enrolled learners** (`$493,030.00` in gross tuition) across three cohorts (`2026-Q1` through `2026-Q3`) and four technical tracks (`Data_Analytics`, `Backend_Python`, `Cloud_DevOps`, `Cybersecurity`) to isolate the statistical determinants of graduation and refund exposure.

---

## Quantitative Results (Simulated Scenario)

| Dimension / Segment | Sample (`n`) | Completion Rate | Refund Rate (`USD`) | Analytical Takeaway |
| :--- | :---: | :---: | :---: | :--- |
| **Total Portfolio** | `720` | **`50.00%`** (`360`) | **`12.78%`** (`$50,292.00`) | **`10.20%`** refund exposure on gross tuition (`$442,738.00` net); median **`7.30 hrs/wk`** (`P90 = 11.90 hrs`). |
| **Modality (`Live_Mentored` vs `Self_Paced`)** | `290` / `430` | **`76.55%`** vs **`32.09%`** | `5.17%` (`$15,394.00`) vs **`17.91%`** (`$34,898.00`) | `Live_Mentored` achieves **2.39×** higher completion and **`9.80 hrs/wk`** median study (`IQR 3.50`) vs `5.20 hrs/wk` (`IQR 4.50`). |
| **14-Day Activation (`>=4` vs `<4` sessions)** | `468` / `252` | **`69.87%`** vs **`13.10%`** | `3.85%` (`$13,538.00`) vs **`29.37%`** (`$36,754.00`) | Reaching **4+ sessions in 14 days** boosts graduation **5.34×**; `<4` sessions multiplies refund rate **7.63×** and drives **`73.08%`** of refunded dollars. |
| **Cohorts (`Q1` / `Q2` / `Q3`)** | `213` / `234` / `273` | `60.09%` / `53.85%` / **`38.83%`** | `7.98%` / `12.39%` / **`16.85%`** | **21.27 pp** completion drop from `2026-Q1` to `2026-Q3` as `Self_Paced` share rose (`54.46%` → `64.84%`) and median study fell (`8.10` → `6.70 hrs/wk`). |
| **Tracks (`Data` / `Cyber` / `Backend` / `Cloud`)** | `230` / `110` / `221` / `159` | **`60.87%`** / `51.82%` / `43.89%` / **`41.51%`** | `11.30%` / `12.73%` / **`14.48%`** / `12.58%` | `Backend_Python` logs the highest refund dollar volume (`$16,721.00`); `Data_Analytics` leads module progress (`88.25%` median). |
| **Outcome Split (`Completed` vs `Non-Completed`)** | `360` / `360` | `100.00%` vs `0.00%` | `1.39%` (`$4,433.00`) vs **`24.17%`** (`$45,859.00`) | Graduates sustain **`9.05 hrs/wk`** (`IQR 3.90`, `P90 = 13.00 hrs`) and `93.50%` modules; non-completers average **`5.00 hrs/wk`** (`IQR 4.80`) and `31.95%`. |

---

## Diagnostic Visualizations

![14-Day Early Activation and Quarterly Cohort Evolution](./plots/01_onboarding_activation_and_cohorts.png)

![Weekly Study Hours by Modality and Refunds by Track](./plots/02_study_hours_and_track_refunds.png)

---

## Operational Recommendations

1. **Automated 14-day onboarding intervention (`< 4` sessions):** Trigger proactive mentor outreach whenever a learner logs fewer than **4 sessions** in their first two weeks — this segment (`35.00%` of enrollments) accounts for **`73.08%`** (`$36,754.00`) of total refunds and completes at just `13.10%`.
2. **Structured pacing checkpoints for `Self_Paced` and high-friction tracks:** Introduce weekly check-in sprints and guided labs in `Self_Paced` cohorts (especially `Backend_Python` and `Cloud_DevOps`) to lift weekly study time from `5.20 hrs/wk` toward the graduate operating band (`7.20–11.10 hrs/wk`).

---

## Execution

- **Dataset:** `./data/edtech_learners_2026.csv` (`720` rows × `10` variables)
- **Script:** `./edtech_cohort_eda.py`

```bash
python edtech_cohort_eda.py
```

**Verified Script Console Output:**

```text
=== EXECUTIVE KPI SUMMARY ===
  total_learners: 720
  completed_learners: 360
  completion_rate_pct: 50.0
  refund_requests: 92
  refund_rate_pct: 12.78
  gross_tuition_usd: 493030.0
  refund_exposure_usd: 50292.0
```
