# FinTech Credit Default Risk Scoring & Threshold Optimization ML

> **Idioma / Language:** **Español** | [English](./README.en.md)

![Track](https://img.shields.io/badge/track-Applied%20ML-E60012?style=flat)
![Stack](https://img.shields.io/badge/python-Scikit--Learn-3776AB?style=flat)
![Audit](https://img.shields.io/badge/powershell-5.1%2B-5391FE?style=flat)
![Sample](https://img.shields.io/badge/sample-800%20simulated%20applications-181717?style=flat)

> **Datos y Metodología:** Este ejercicio utiliza un dataset sintético de solicitudes de crédito para simular un escenario de riesgo asimétrico (`65% LGD` vs `14% NIM`) y practicar clasificación y calibración de umbrales en `Scikit-Learn`. Las pérdidas y utilidades reportadas corresponden al escenario simulado y no a cartera bancaria real.

## Contexto del Problema

En originación de crédito digital para consumo y PYMEs, aprobar solicitudes mediante reglas heurísticas estáticas o cortar probabilidades de incumplimiento (*PD*) en el umbral estándar de `0.50` subestima el costo asimétrico del riesgo: cada falso negativo genera una pérdida estimada del **65% (*LGD*)** sobre el principal prestado, frente a un margen neto de intereses (**NIM**) del **14%** sobre préstamos sanos. Este caso evalúa **800 solicitudes de crédito** (`$15,453,800.00` en principal demandado) para cuantificar los impulsores de riesgo crediticio y calibrar el punto de corte óptimo que maximiza el margen neto del portafolio.

---

## Resultados Cuantitativos (Escenario Simulado)

### 1. Diagnóstico del Portafolio y Segmentos de Riesgo (`n = 800`)

Sobre las **800 solicitudes**, se registraron **227 incumplimientos (`28.38%`)**, exponiendo **`$3,872,900.00`** de capital en default (**`$2,517,385.00`** de pérdida realizada asumiendo `65%` LGD).

| Dimensión / Segmento | Muestra (`n`) | Defaults | Tasa de Default | Capital en Default / Lectura Analítica |
| :--- | :---: | :---: | :---: | :--- |
| **Portafolio Total** | `800` | `227` | **`28.38%`** | **`$3,872,900.00`** en default (`$2,517,385.00` pérdida con `65%` LGD). |
| **Score `Subprime (<620)`** | `131` | `93` | **`70.99%`** | `$1,394,600.00` (`36.01%` del capital en default; **15.85×** vs. `Super-Prime`). |
| **Score `Near-Prime (620–679)`** | `291` | `99` | **`34.02%`** | **`$1,786,200.00`** (**`46.12%`** del principal incumplido total). |
| **Score `Prime (680–739)`** | `244` | `29` | `11.89%` | `$582,300.00` (`15.03%` del capital en default). |
| **Score `Super-Prime (740+)`** | `134` | `6` | **`4.48%`** | `$109,800.00` (`2.83%` del capital en default). |
| **DTI `< 35%` vs. `>= 35%`** | `412` / `388` | `57` / `170` | `13.83%` vs. **`43.81%`** | Endeudamiento `>= 35%` multiplica la tasa de default por **3.17×**. |
| **Morosidad 24m (`0` / `1` / `2+`)** | `569` / `131` / `100` | `111` / `50` / `66` | `19.51%` / `38.17%` / **`66.00%`** | Acumular `2+` atrasos eleva el riesgo **3.38×** frente a historial limpio. |
| **Propósito (`Debt_Consol.` vs. `Equip.`)** | `255` / `137` | `85` / `30` | **`33.33%`** vs. `21.90%` | Consolidación de deuda presenta la mayor incidencia; `Working_Capital` alcanza `28.06%`. |

### 2. Evaluación del Modelo y Optimización de Umbral (`Test n = 160`)

En el split determinístico **80/20** (`Train n = 640`, `29.53%` defaults; `Test n = 160`, `38` defaults = `23.75%`, `$2,372,500.00` sanos vs. `$607,700.00` en default), la **Regresión Logística L2** alcanzó **`ROC-AUC = 0.8589`**, **`PR-AUC = 0.7682`** y **`Brier Score = 0.1101`**:

| Política / Umbral (`PD >= t`) | `TP / FP / TN / FN` | Precision | Recall | `F1-Score` | Pérdida Crediticia (`65%` LGD) | Utilidad Neta (`14%` NIM - LGD) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Sin Filtro (Aprobar Todo)** | `0 / 122 / 0 / 38` | `—` | `0.00%` | `—` | **`$395,005.00`** | **`-$62,855.00`** |
| **Regla Heredada (`score<620 OR delinq>=2`)** | `25 / 11 / 111 / 13` | `69.44%` | `65.79%` | `0.6757` | `—` | `—` |
| **Logística `t = 0.50` (Estándar)** | `24 / 12 / 110 / 14` | **`66.67%`** | `63.16%` | `0.6486` | `$158,665.00` | `$143,847.00` |
| **Logística `t = 0.35` (Balanceado)** | `29 / 19 / 103 / 9` | `60.42%` | `76.32%` | **`0.6744`** | `$111,540.00` | `$174,284.00` |
| **Logística `t = 0.30`** | `30 / 25 / 97 / 8` | `54.55%` | `78.95%` | `0.6452` | `$102,895.00` | `$169,153.00` |
| **Logística `t = 0.25` (Óptimo Económico)** | `31 / 26 / 96 / 7` | `54.39%` | **`81.58%`** | `0.6526` | **`$95,030.00`** | **`$174,904.00`** |
| **Logística `t = 0.20` (Conservador)** | `32 / 38 / 84 / 6` | `45.71%` | `84.21%` | `0.5926` | `$83,265.00` | `$158,291.00` |

- En el escenario simulado, calibrar el punto de corte a **`t = 0.25`** eleva el *Recall* de **`63.16%` a `81.58%`** y simula una reducción del **`40.11%`** en la pérdida crediticia modelada (`$158,665.00` → **`$95,030.00`** frente a `t = 0.50`), incrementando la utilidad neta simulada en **`+$31,057.00`**.

### 3. Principales *Feature Drivers* Estandarizados

| Predictor | Coeficiente Log-Odds (`β`) | *Odds Ratio* (`+1 SD`) | Dirección del Efecto |
| :--- | :---: | :---: | :--- |
| **`credit_score`** | **`-1.0300`** | `0.357×` | Factor protector dominante sobre la probabilidad de incumplimiento. |
| **`dti_pct`** | **`+0.6798`** | **`1.973×`** | Principal impulsor de riesgo; casi duplica los *odds* por cada desviación estándar. |
| **`delinquencies_24m`** | **`+0.6515`** | **`1.918×`** | Segunda señal de riesgo más fuerte por reincidencia reciente. |
| **`credit_utilization_pct`** | **`+0.5764`** | **`1.780×`** | Presión de liquidez rotativa altamente predictiva de default. |
| **`purpose_Equipment_Lease`** | `-0.1392` | `0.870×` | Menor tasa de incumplimiento relativa frente a otros destinos de crédito. |
| **`employment_years`** | `-0.0855` | `0.918×` | Estabilidad laboral reduce marginalmente el riesgo de incumplimiento. |

---

## Visualizaciones Diagnósticas

![Curvas ROC y Optimización Económica de Umbral](./plots/01_roc_curves_and_threshold_profit.png)

![Impulsores Estandarizados de Riesgo y Exposición por Tramo de Score](./plots/02_feature_drivers_and_score_tiers.png)

---

## Recomendaciones Operativas

1. **Despliegue con umbral económico dinámico (`t = 0.25` / banda de revisión manual `0.25–0.35`):** Sustituir el corte por defecto de `0.50` y la regla heredada por un flujo de dos niveles: aprobación automática con `PD < 0.25`, verificación documental de ingresos/DTI en la franja `0.25 <= PD < 0.35` y rechazo automático sobre `PD >= 0.35`.
2. **Contención específica en segmento `Near-Prime` (`620–679`) con `DTI >= 35%`:** Dado que `Near-Prime` concentra el **`46.12%`** (`$1,786,200.00`) del capital en default y un `DTI >= 35%` eleva la tasa de incumplimiento a **`43.81%`**, exigir co-deudor o reducción de monto aprobado para mantener la relación deuda/ingreso por debajo del `35%`.

---

## Ejecución

- **Dataset:** `./data/fintech_loan_applications_2026.csv` (`800` registros × `13` variables)
- **Pipeline Scikit-Learn (Python):** `./credit_risk_ml_pipeline.py` (entrena `LogisticRegression`, `RandomForestClassifier` y `GradientBoostingClassifier` y exporta métricas en `./output/`)
- **Auditoría determinística (PowerShell 5.1+):** `./credit_risk_audit.ps1` (regenera el dataset determinístico y verifica las métricas del scorecard logístico)

```bash
python credit_risk_ml_pipeline.py
```

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\credit_risk_audit.ps1
```

**Salida Verificada del Script:**

```text
=== LOGISTIC REGRESSION THRESHOLD ECONOMICS ===
 threshold  tp  fp  tn  fn  precision  recall  f1_score  credit_loss_usd  net_profit_usd
      0.50  24  12 110  14     0.6667  0.6316    0.6486         158665.0        143847.0
      0.25  31  26  96   7     0.5439  0.8158    0.6526          95030.0        174904.0
```
