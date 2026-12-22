# EdTech Cohort Completion & Early Engagement EDA

> **Idioma / Language:** **Español** | [English](./README.en.md)

![Track](https://img.shields.io/badge/track-EDA-E60012?style=flat)
![Stack](https://img.shields.io/badge/python-Pandas-3776AB?style=flat)
![Sample](https://img.shields.io/badge/sample-720%20simulated%20learners-181717?style=flat)

> **Datos y Metodología:** Este ejercicio utiliza un dataset sintético de cohortes EdTech para simular patrones de activación temprana, finalización y reembolsos en Python/Pandas. Los resultados corresponden al escenario simulado y no a registros reales de estudiantes.

## Contexto del Problema

En plataformas EdTech basadas en cohortes, medir únicamente la tasa global de finalización oculta la erosión progresiva entre trimestres, el impacto de la modalidad de estudio y la concentración de reembolsos en usuarios que no superan la ventana crítica de incorporación (*onboarding*). Este análisis exploratorio evalúa **720 estudiantes** (`$493,030.00` en matrícula bruta) distribuidos en tres cohortes (`2026-Q1` a `2026-Q3`) y cuatro rutas técnicas (`Data_Analytics`, `Backend_Python`, `Cloud_DevOps`, `Cybersecurity`) para aislar los determinantes estadísticos de finalización y exposición a devoluciones.

---

## Resultados Cuantitativos (Escenario Simulado)

| Dimensión / Segmento | Muestra (`n`) | Tasa de Finalización | Tasa de Reembolso (`USD`) | Lectura Analítica |
| :--- | :---: | :---: | :---: | :--- |
| **Portafolio Total** | `720` | **`50.00%`** (`360`) | **`12.78%`** (`$50,292.00`) | Exposición del **`10.20%`** sobre ingresos brutos (`$442,738.00` netos); mediana de **`7.30 h/sem`** (`P90 = 11.90 h`). |
| **Modalidad (`Live_Mentored` vs `Self_Paced`)** | `290` / `430` | **`76.55%`** vs **`32.09%`** | `5.17%` (`$15,394.00`) vs **`17.91%`** (`$34,898.00`) | `Live_Mentored` logra **2.39×** más finalización y una mediana de **`9.80 h/sem`** (`IQR 3.50`) frente a `5.20 h/sem` (`IQR 4.50`). |
| **Activación 14d (`>=4` vs `<4` sesiones)** | `468` / `252` | **`69.87%`** vs **`13.10%`** | `3.85%` (`$13,538.00`) vs **`29.37%`** (`$36,754.00`) | Superar **4 sesiones en 14 días** eleva la finalización en **5.34×**; `<4` sesiones multiplica el reembolso **7.63×** y concentra **`73.08%`** del monto devuelto. |
| **Cohortes (`Q1` / `Q2` / `Q3`)** | `213` / `234` / `273` | `60.09%` / `53.85%` / **`38.83%`** | `7.98%` / `12.39%` / **`16.85%`** | Caída de **21.27 pp** entre `2026-Q1` y `2026-Q3` al subir el mix `Self_Paced` (`54.46%` → `64.84%`) y bajar la mediana de estudio (`8.10` → `6.70 h/sem`). |
| **Rutas (`Data` / `Cyber` / `Backend` / `Cloud`)** | `230` / `110` / `221` / `159` | **`60.87%`** / `51.82%` / `43.89%` / **`41.51%`** | `11.30%` / `12.73%` / **`14.48%`** / `12.58%` | `Backend_Python` acumula el mayor monto en reembolsos (`$16,721.00`); `Data_Analytics` lidera el avance modular (`88.25%` mediana). |
| **Distribución (`Completed` vs `Non-Completed`)** | `360` / `360` | `100.00%` vs `0.00%` | `1.39%` (`$4,433.00`) vs **`24.17%`** (`$45,859.00`) | Quienes finalizan sostienen **`9.05 h/sem`** (`IQR 3.90`, `P90 = 13.00 h`) y `93.50%` de módulos; desertores marcan **`5.00 h/sem`** (`IQR 4.80`) y `31.95%`. |

---

## Visualizaciones Diagnósticas

![Activación Temprana en 14 Días y Evolución Trimestral](./plots/01_onboarding_activation_and_cohorts.png)

![Horas de Estudio por Modalidad y Reembolsos por Ruta](./plots/02_study_hours_and_track_refunds.png)

---

## Recomendaciones Operativas

1. **Intervención automática en la ventana de 14 días (`< 4` sesiones):** Configurar alertas de seguimiento para cuentas que no alcancen **4 sesiones** en sus primeras dos semanas, ya que este segmento (`35.00%` de la base) explica el **`73.08%`** (`$36,754.00`) de los reembolsos y apenas completa al `13.10%`.
2. **Acompañamiento guiado en `Self_Paced` y rutas técnicas de mayor fricción:** Incorporar sesiones de *check-in* semanales y laboratorios guiados en `Self_Paced` (especialmente en `Backend_Python` y `Cloud_DevOps`) para elevar la dedicación semanal desde `5.20 h/sem` hacia el umbral operativo de los graduados (`7.20–11.10 h/sem`).

---

## Ejecución

- **Dataset:** `./data/edtech_learners_2026.csv` (`720` registros × `10` variables)
- **Script:** `./edtech_cohort_eda.py`

```bash
python edtech_cohort_eda.py
```

**Salida Verificada del Script:**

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
