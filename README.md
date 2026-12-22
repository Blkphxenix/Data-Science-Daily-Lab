# Data Science Daily Lab

> **Idioma / Language:** **Español** | [English](./README.en.md)

![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat)
![PowerShell](https://img.shields.io/badge/powershell-5.1%2B-5391FE?style=flat)
![License](https://img.shields.io/badge/license-MIT-E60012?style=flat)
![Focus](https://img.shields.io/badge/focus-EDA%20%7C%20ETL%20%7C%20IT%20%7C%20SQL%20%7C%20ML%20%7C%20BI-181717?style=flat)

Repositorio continuo de casos prácticos de **Ciencia de Datos, Operaciones IT, SQL Analítico, ETL y Business Intelligence** desarrollados por **Julián E. De La Cruz (`@Blkphxenix`)**.

Los proyectos rotan automáticamente entre seis áreas técnicas:

1. **Exploratory Data Analysis (EDA)** — Distribuciones estadísticas, retención por cohortes y análisis de correlaciones (`Python`, `Pandas`, `Seaborn`).
2. **Automated ETL & Data Quality** — Limpieza programática, validación de esquemas y tratamiento de anomalías en datos transaccionales.
3. **IT Operations, Infrastructure & Systems** — Automatización SysAdmin (`PowerShell`, `Python`), telemetría de servidores y redes, análisis de logs/seguridad y métricas ITSM (`SLA`, `MTTR`, gestión de incidentes).
4. **Relational SQL Analytics** — Esquemas relacionales, `CTEs`, *Window Functions*, segmentación RFM y métricas operativas.
5. **Applied Machine Learning** — Clasificación, regresión, *clustering* y *forecasting* con métricas orientadas a negocio.
6. **Business Intelligence & Star Schema** — Modelado dimensional (*Star Schema*) y diseño de indicadores `DAX`.

---

## Catálogo de Proyectos

| # | Fecha | Caso de Estudio | Área | Stack | Hallazgo Principal |
| :-: | :---: | :--- | :--- | :--- | :--- |
| **01** | `2026-12-14` | [B2B SaaS Customer Churn & Revenue Retention EDA](./projects/2026-12-14-saas-customer-churn-eda/) | `EDA` | `Python` · `Pandas` | Facturación mensual presenta **36.64%** de churn (**2.97×** anual); superar **45%** de adopción reduce la fuga de **57.69%** a **22.65%**. |
| **02** | `2026-12-15` | [E-Commerce Order & Payment Reconciliation ETL](./projects/2026-12-15-ecommerce-orders-etl-quality/) | `ETL` | `Python` · `Pandas` | De **780** filas crudas se depuraron **30** duplicados y **114** anomalías; aislar **14** *outliers* evitó **$210,121.56** de ingresos fantasma (`$184,392.23` netos). |
| **03** | `2026-12-16` | [Hybrid Server Fleet Telemetry & ITSM SLA Diagnostics](./projects/2026-12-16-hybrid-server-telemetry-itsm-sla/) | `IT` | `PowerShell` · `Python` | Nodos `Outdated_Critical` sufren **78.52%** de *SLA breach* (**17.72×** vs. `Compliant`); `onprem-dc2` concentra **92.59 ms** de latencia y **52.13%** de incumplimiento. |
| **04** | `2026-12-17` | [B2B Wholesale Supply Chain Inventory & Account RFM Analytics](./projects/2026-12-17-b2b-supply-chain-rfm-inventory-sql/) | `SQL` | `SQL` · `Python` | `Champions` + `Loyal` (`48.75%`) generan **80.75%** (`$1,710,158.00`) del ingreso neto; `WH-SUR` acumula **42.40%** (`$68,350.00`) del ingreso perdido y **34.31%** de *stockouts*. |
| **05** | `2026-12-17` | [FinTech Credit Default Risk Scoring & Threshold Optimization ML](./projects/2026-12-17-fintech-credit-default-risk-ml/) | `ML` | `Python` · `Scikit-Learn` · `PowerShell` | Regresión Logística logra **0.8589** `ROC-AUC` (`0.7682` `PR-AUC`); calibrar el umbral a **t=0.25** eleva el *Recall* a **81.58%** y recorta la pérdida crediticia en **40.11%** (`$158,665` → `$95,030`), maximizando la utilidad neta en **$174,904.00**. |
| **06** | `2026-12-18` | [Healthcare Outpatient Revenue Cycle & Payer Mix Star Schema BI](./projects/2026-12-18-healthcare-rcm-star-schema-bi/) | `BI` | `Star Schema` · `DAX` · `SQL` · `Python` | **74.51%** *Net Collection Rate* (`$101,181.22` de fuga); `FAC-03` concentra **`44.76%`** de la fuga (`51.91%` NCR, `-$12,754.39` margen operativo) y `Missing_Prior_Auth` explica **`49.29%`** (`$49,868.91`) del monto rechazado. |
| **07** | `2026-12-19` | [EdTech Cohort Completion & Early Engagement EDA](./projects/2026-12-19-edtech-cohort-completion-eda/) | `EDA` | `Python` · `Pandas` | **`50.00%`** de finalización (`360/720`) y **`$50,292.00`** en reembolsos (`10.20%` del ingreso bruto); superar **`4`** sesiones en 14 días eleva la graduación **5.34×** (`69.87%` vs `13.10%`), mientras `<4` sesiones concentra **`73.08%`** del monto devuelto. |
| **08** | `2026-12-20` | [Smart-Grid Commercial Energy Metering & Tariff Billing ETL](./projects/2026-12-20-smart-grid-metering-etl-quality/) | `ETL` | `Python` · `Pandas` | De **840** lecturas crudas se depuraron **40** duplicados y **141** anomalías (**`659`** en *Silver*, `82.38%` retención); aislar **16** *outliers* (`>9,421.66 kWh`) evitó **`$137,143.87`** de facturación fantasma (**`$194,915.91`** netos conciliados). |
| **09** | `2026-12-21` | [Active Directory, VPN & Bastion Auth Log Anomaly Audit](./projects/2026-12-21-ad-vpn-auth-log-anomaly-audit/) | `IT` | `PowerShell` · `Python` | De **760** eventos SIEM, **`Bypassed_Legacy`** eleva **19.75×** el compromiso (`30.61%` vs `1.55%` `Verified`); `Cloud_Hosting` + `Anonymizer_VPN` (`22.50%`) concentran **`91.58%`** de los compromisos y `Privileged_Admin` incumple **`54.66%`** del SLA de `15 min`. |

---

## Ejecución Local

```bash
git clone https://github.com/Blkphxenix/Data-Science-Daily-Lab.git
cd Data-Science-Daily-Lab
pip install -r requirements.txt
```

Cada caso de estudio dentro de [`projects/`](./projects/) es autocontenido e incluye sus scripts de validación y datasets reproducibles.

---

## Licencia

Distribuido bajo licencia [MIT](./LICENSE).
