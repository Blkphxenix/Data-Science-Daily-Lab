# Industrial Predictive Maintenance & Downtime Risk ML

> **Idioma / Language:** **Español** | [English](./README.en.md)

![Track](https://img.shields.io/badge/track-Applied%20ML-E60012?style=flat)
![Stack](https://img.shields.io/badge/python-Scikit--Learn-3776AB?style=flat)
![Data](https://img.shields.io/badge/IIoT-Synthetic%20Telemetry-334155?style=flat)
![Sample](https://img.shields.io/badge/sample-850%20simulated%20cycles-181717?style=flat)

> **Datos y Metodología:** Este ejercicio utiliza un dataset sintético determinístico de telemetría industrial IIoT (`850` ciclos de inspección generados mediante semilla fija) para simular el riesgo asimétrico entre mantenimiento preventivo planificado (`$420` por intervención) y paros no programados (`$3,600–$5,900` base según criticidad del activo), practicando clasificación y optimización de umbrales en `Scikit-Learn`. Todas las cifras corresponden al escenario simulado y no a registros reales de planta.

## Contexto del Problema

En manufactura discreta y líneas de proceso continuo, programar intervenciones bajo reglas fijas de umbral (`spindle_temp_c >= 80°C` o `vibration_rms_mms >= 6.2 mm/s`) o clasificar probabilidades de falla (*P(falla 7d)*) con el punto de corte estándar `t = 0.50` subestima el costo asimétrico de los falsos negativos: dejar pasar una falla inminente genera un paro no planificado promedio cercano a **`$4,986`** en la muestra de prueba, frente a **`$420`** de una orden preventiva programada (~`11.9×` más costoso). Este caso evalúa **850 ciclos operativos** en cuatro clases de activos (`CNC_Mill`, `Hydraulic_Press`, `Rotary_Compressor`, `Packaging_Robot`) para modelar los impulsores de falla a 7 días y calibrar el umbral económico óptimo.

---

## Resultados Cuantitativos (Escenario Simulado)

### 1. Diagnóstico de Telemetría y Segmentos de Riesgo (`n = 850`)

Sobre los **850 ciclos simulados**, se registraron **290 fallas a 7 días (`34.12%`)**, acumulando **`$1,451,284.47`** en exposición total por paros no programados.

| Dimensión / Segmento | Ciclos (`n`) | Fallas 7d | Tasa de Falla | Exposición a Paros / Lectura Analítica |
| :--- | :---: | :---: | :---: | :--- |
| **Flota Total** | `850` | `290` | **`34.12%`** | **`$1,451,284.47`** de exposición acumulada por paros no planificados. |
| **Estrategia `Condition_Based`** | `295` | `44` | **`14.92%`** | `$221,869.81` (`3.80×` menor incidencia que `Reactive_Deferred`). |
| **Estrategia `Scheduled_Standard`** | `382` | `148` | `38.74%` | `$746,853.70` de exposición (`51.46%` del costo total de paros). |
| **Estrategia `Reactive_Deferred`** | `173` | `98` | **`56.65%`** | `$482,560.96`; el diferimiento reactivo multiplica el riesgo de falla. |
| **Horas desde PM `0–250h`** | `114` | `2` | **`1.75%`** | `$11,093.62`; ventana operativa de desgaste mínimo. |
| **Horas desde PM `251–450h`** | `310` | `36` | `11.61%` | `$182,429.19`; transición hacia desgaste moderado. |
| **Horas desde PM `451–650h`** | `322` | `163` | **`50.62%`** | **`$817,343.67`** (`56.32%` de toda la exposición financiera de flota). |
| **Horas desde PM `651h+`** | `104` | `89` | **`85.58%`** | `$440,417.99` (**48.9×** frente al tramo `0–250h`). |
| **Alarmas 7d (`0` / `1–2` / `3+`)** | `353` / `402` / `95` | `51` / `165` / `74` | `14.45%` / `41.04%` / **`77.89%`** | Acumular `3+` alarmas eleva la probabilidad de falla **5.39×**. |
| **Vibración (`<5.5` vs `>=5.5 mm/s`)** | `497` / `353` | `81` / `209` | `16.30%` vs **`59.21%`** | Vibración `>=5.5 mm/s` concentra **`$1,062,918.75`** (`73.24%` del impacto). |

### 2. Evaluación de Modelos y Optimización Económica de Umbral (`Test n = 170`)

En la partición determinística **80/20** (`Train n = 680`, `Test n = 170` con `58` fallas = `34.12%` y costo *Run-to-Failure* de **`$289,188.60`**), la **Regresión Logística L2** superó en discriminación y calibración a los ensambles de árboles (`CV5 ROC-AUC = 0.9123`, **`Test ROC-AUC = 0.9278`**, **`PR-AUC = 0.8775`**, **`Brier Score = 0.0996`**; frente a `RandomForestClassifier` con `0.9179` ROC-AUC y `GradientBoostingClassifier` con `0.9130` ROC-AUC).

| Política / Umbral (`P >= t`) | `TP / FP / TN / FN` | Precision | Recall | `F1-Score` | Costo PM (`$420`) | Paros Omitidos | Costo Total Simulado |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Sin Preventivo (Run-to-Failure)** | `0 / 0 / 112 / 58` | `—` | `0.00%` | `—` | `$0.00` | `$289,188.60` | **`$289,188.60`** |
| **Regla Planta (`temp>=80 OR vib>=6.2`)** | `36 / 16 / 96 / 22` | `69.23%` | `62.07%` | `0.6545` | `$21,840.00` | `$102,935.29` | `$124,775.29` |
| **Logística `t = 0.50` (Estándar)** | `43 / 10 / 102 / 15` | **`81.13%`** | `74.14%` | `0.7748` | `$22,260.00` | `$74,175.29` | `$96,435.29` |
| **Logística `t = 0.35`** | `50 / 14 / 98 / 8` | `78.12%` | `86.21%` | **`0.8197`** | `$26,880.00` | `$40,445.64` | `$67,325.64` |
| **Logística `t = 0.25`** | `52 / 21 / 91 / 6` | `71.23%` | `89.66%` | `0.7939` | `$30,660.00` | `$30,191.37` | `$60,851.37` |
| **Logística `t = 0.15`** | `55 / 38 / 74 / 3` | `59.14%` | `94.83%` | `0.7285` | `$39,060.00` | `$14,614.69` | `$53,674.69` |
| **Logística `t = 0.10` (Óptimo Económico)** | `56 / 49 / 63 / 2` | `53.33%` | **`96.55%`** | `0.6871` | `$44,100.00` | **`$8,747.84`** | **`$52,847.84`** |

- En el escenario simulado, ajustar el umbral a **`t = 0.10`** eleva el *Recall* de **`74.14%` a `96.55%`**, reduciendo las fallas omitidas de `15` a `2` y simulando una reducción del **`45.20%`** en el costo total frente al corte estándar `t = 0.50` (`$96,435.29` → **`$52,847.84`**) y del **`81.73%`** frente a operar sin mantenimiento preventivo (`$289,188.60`).

### 3. Principales *Feature Drivers* Estandarizados

| Predictor | Coeficiente Log-Odds (`β`) | *Odds Ratio* (`+1 SD`) | Interpretación Operativa |
| :--- | :---: | :---: | :--- |
| **`alarm_count_7d`** | **`+0.8446`** | **`2.327×`** | Principal señal temprana; cada `+1 SD` en alarmas más que duplica los *odds* de falla. |
| **`operating_hours_since_pm`** | **`+0.8281`** | **`2.289×`** | Segundo impulsor dominante; refleja desgaste acumulado entre intervenciones. |
| **`spindle_temp_c`** | **`+0.7379`** | **`2.092×`** | Sobrecarga térmica en husillo/rodamiento fuertemente asociada a paro en 7 días. |
| **`asset_class_Rotary_Compressor`** | `-0.5321` | `0.587×` | Menor propensión base frente a `CNC_Mill` tras controlar por desgaste y temperatura. |
| **`asset_class_Packaging_Robot`** | `-0.5017` | `0.606×` | Menor carga térmica/mecánica relativa en comparación con prensas y fresadoras. |
| **`vibration_rms_mms`** | **`+0.4663`** | **`1.594×`** | Desbalance o holgura mecánica; refuerza la señal térmica en activos rotativos. |
| **`motor_current_amp`** | **`+0.3753`** | **`1.455×`** | Incremento de amperaje por fricción o esfuerzo mecánico adicional. |
| **`oil_pressure_bar`** | **`-0.3644`** | `0.695×` | Factor protector; caídas en presión hidráulica/lubricación elevan el riesgo de paro. |

---

## Visualizaciones Diagnósticas

![Curvas ROC y Optimización de Costo de Mantenimiento](./plots/01_roc_and_maintenance_cost_optimization.png)

![Impulsores Estandarizados de Falla y Riesgo por Horas desde PM](./plots/02_feature_drivers_and_asset_risk_tiers.png)

---

## Recomendaciones Operativas

1. **Despliegue de despacho preventivo escalonado (`t = 0.10` y banda de inspección rápida `0.10–0.25`):** Reemplazar la regla fija de planta y el umbral `0.50` por un protocolo CMMS automatizado: inspección predictiva obligatoria cuando `P(falla) >= 0.10`, priorizando orden inmediata de intervención si `P(falla) >= 0.25` (`89.66%` *Recall* con menor carga de técnicos).
2. **Tope duro de horas operativas en `450h` y migración desde `Reactive_Deferred`:** Dado que el tramo `451–650h` concentra **`56.32%`** (`$817,343.67`) de la exposición financiera y `651h+` alcanza **`85.58%`** de falla, bloquear la programación de turnos extendidos sin inspección previa al superar `450` horas o acumular `>= 2` alarmas semanales.

---

## Ejecución

- **Generador determinístico:** `./generate_dataset.py` (produce `./data/industrial_asset_telemetry_2026.csv`, `850` filas × `16` columnas)
- **Pipeline Scikit-Learn:** `./predictive_maintenance_ml_pipeline.py` (entrena modelos, optimiza costos por umbral, exporta CSVs en `./output/` y gráficos en `./plots/`)

```bash
python projects/2026-12-24-industrial-predictive-maintenance-ml/generate_dataset.py
python projects/2026-12-24-industrial-predictive-maintenance-ml/predictive_maintenance_ml_pipeline.py
```

**Salida Verificada del Script:**

```text
=== MODEL BENCHMARK (TEST HOLDOUT n=170) ===
                     model  cv5_roc_auc  test_roc_auc  test_pr_auc  brier_score
        LogisticRegression       0.9123        0.9278       0.8775       0.0996
    RandomForestClassifier       0.9079        0.9179       0.8676       0.1105
GradientBoostingClassifier       0.8969        0.9130       0.8580       0.1136

=== LOGISTIC REGRESSION THRESHOLD ECONOMICS ===
 threshold  tp  fp  tn  fn  precision  recall  f1_score  pm_dispatch_usd  missed_breakdown_usd  total_cost_usd  net_savings_vs_rtf_usd
      0.50  43  10 102  15     0.8113  0.7414    0.7748          22260.0              74175.29        96435.29               192753.31
      0.10  56  49  63   2     0.5333  0.9655    0.6871          44100.0               8747.84        52847.84               236340.76

Optimal threshold t=0.10 -> Total Cost=$52,847.84 (-45.20% vs t=0.50 [$96,435.29], -81.73% vs Run-to-Failure [$289,188.60])
```
