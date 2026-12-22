# B2B SaaS Customer Churn & Revenue Retention EDA

> **Idioma / Language:** **Español** | [English](./README.en.md)

![Track](https://img.shields.io/badge/track-EDA-E60012?style=flat)
![Stack](https://img.shields.io/badge/python-Pandas-3776AB?style=flat)
![Sample](https://img.shields.io/badge/sample-600%20simulated%20accounts-181717?style=flat)

> **Datos y Metodología:** Este ejercicio utiliza un dataset generado sintéticamente para simular un escenario realista de retención B2B SaaS en un entorno controlado de práctica en Python/Pandas. Las cifras y conclusiones corresponden a la simulación reproducible y no representan registros reales de clientes o empresas.

## Contexto del Problema

En modelos de suscripción B2B, analizar únicamente la cancelación de cuentas (*Logo Churn*) oculta el impacto real sobre los ingresos recurrentes mensuales (**MRR en riesgo**) y los umbrales tempranos de activación de producto. Este análisis examina **600 cuentas SaaS** (`$182,612.50/mes` en MRR) distribuidas en planes `Starter`, `Growth` y `Enterprise` para identificar los factores operativos detrás de la pérdida de clientes.

---

## Resultados Cuantitativos (Escenario Simulado)

| Dimensión / Segmento | Muestra (`n`) | Tasa de Churn | Lectura Analítica |
| :--- | :---: | :---: | :--- |
| **Portafolio Total** | `600` | **`24.17%`** (`145`) | **`$33,617.50/mes` de MRR perdido** (`18.41%` de churn sobre ingresos). |
| **Facturación Mensual vs. Anual** | `292` / `308` | **`36.64%`** vs **`12.34%`** | Los contratos mensuales cancelan a **2.97×** la tasa de los anuales. |
| **Adopción (`<45%` vs `>=45%`)** | `78` / `522` | **`57.69%`** vs **`22.65%`** | Superar el umbral del **45% de adopción** reduce el riesgo en **2.55×**. |
| **Antigüedad (`1–6m` vs `25m+`)** | `103` / `143` | **`48.54%`** vs **`11.89%`** | La mayor caída ocurre durante los primeros 6 meses de *onboarding*. |
| **Nivel de Plan (`Starter` / `Growth` / `Enterprise`)** | `244` / `227` / `129` | `29.10%` / `25.11%` / **`13.18%`** | El segmento `Enterprise` retiene al **`86.82%`**, amortiguando el MRR neto. |

---

## Visualizaciones Diagnósticas

![Churn por Contrato y Antigüedad](./plots/01_contract_and_tenure_churn.png)

![Umbral de Adopción Funcional y Exposición de MRR](./plots/02_adoption_threshold_and_mrr.png)

---

## Recomendaciones Operativas

1. **Alerta temprana de activación (`< 45%` adopción en primeros 90 días):** Priorizar acompañamiento técnico cuando una cuenta permanezca bajo `45%` de adopción funcional o acumule `>= 5` tickets de soporte en el primer trimestre.
2. **Migración de planes mensuales a anuales:** Incentivar el paso a facturación anual a partir del tercer mes en cuentas `Starter` y `Growth` activas para moverlas del segmento de riesgo (`36.64%`) al nivel de retención anual (`12.34%`).

---

## Ejecución

- **Dataset:** `./data/saas_customers_2026.csv` (`600` registros × `9` variables)
- **Script:** `./churn_eda_pipeline.py`

```bash
python churn_eda_pipeline.py
```

**Salida Verificada del Script:**

```text
=== EXECUTIVE KPI SUMMARY ===
  total_accounts: 600
  churned_accounts: 145
  logo_churn_pct: 24.17
  total_mrr_usd: 182612.5
  mrr_at_risk_usd: 33617.5
  revenue_churn_pct: 18.41
```
