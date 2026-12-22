# Healthcare Outpatient Revenue Cycle & Payer Mix Star Schema BI

> **Idioma / Language:** **Español** | [English](./README.en.md)

![Track](https://img.shields.io/badge/track-Business%20Intelligence-E60012?style=flat)
![Stack](https://img.shields.io/badge/Star%20Schema%20%7C%20DAX%20%7C%20SQL-336791?style=flat)
![Audit](https://img.shields.io/badge/powershell-5.1%2B-5391FE?style=flat)
![Sample](https://img.shields.io/badge/sample-760%20simulated%20encounters%20%7C%204%20dimensions-181717?style=flat)

> **Datos y Metodología:** Este ejercicio utiliza un modelo dimensional sintético de 5 tablas para simular facturación clínica ambulatoria (*Revenue Cycle Management*) y practicar diseño Star Schema, SQL y medidas DAX. Los montos y tasas reportados pertenecen al escenario simulado y no a registros hospitalarios reales.

## Contexto del Problema

En redes de clínicas ambulatorias, evaluar únicamente el volumen de facturación bruta oculta la erosión real del flujo de caja causada por descuentos contractuales, rechazos de aseguradoras (*claim denials*) y demoras en cuentas por cobrar (*Days in A/R*). Este caso diseña un modelo dimensional **Star Schema** (`4` dimensiones conformadas y `1` tabla de hechos al grano de encuentro clínico con **760 atenciones** entre `2026-06-01` y `2026-11-30`) junto con una librería de medidas **DAX** para diagnosticar la **Tasa de Recaudación Neta (`NCR`)**, fuga por rechazos (*Denial Leakage*) y margen operativo por clínica, pagador y línea de servicio.

---

## Arquitectura Star Schema y Medidas DAX

```text
dim_date (183 días)          ──┐
dim_facility (4 sedes)       ──┼──► fact_patient_encounters (760)
dim_service_line (12 CPTs)   ──┤    [Grano: 1 encuentro / reclamo]
dim_payer (6 aseguradoras)   ──┘
```

- **Integridad referencial (`0` llaves huérfanas):** `dim_date[date_key]`, `dim_facility[facility_id]`, `dim_service_line[service_id]` y `dim_payer[payer_id]` mantienen cardinalidad `1:*` hacia `fact_patient_encounters` (`./sql/01_star_schema_ddl.sql`).
- **Medidas DAX clave (`./dax/rcm_kpi_measures.dax`):**
  - `Net Collection Rate % = DIVIDE([Total Collected Amount], [Net Expected Revenue], 0)`
  - `Denial Leakage $ = CALCULATE(SUMX(fact_patient_encounters, [net_expected_revenue] - [collected_amount]), fact_patient_encounters[claim_status] = "Denied")`
  - `Operating Margin $ = [Contribution Margin $] - [Allocated Fixed Overhead $]`
  - Inteligencia de tiempo sobre `dim_date[full_date]`: `Collected Amount MoM %` (`DATEADD(..., -1, MONTH)`) y `Collected Amount Rolling 3M Avg` (`DATESINPERIOD(..., -3, MONTH)`).

---

## Resultados Cuantitativos (Escenario Simulado)

### 1. Resumen Ejecutivo del Modelo (`n = 760` encuentros)

Sobre **$761,930.00** en cargos brutos, los ajustes contractuales descontaron **$268,336.21** (`35.22%`), dejando **$493,593.79** de ingreso neto esperado. La red recaudó **$367,760.24** (**`74.51%` *Net Collection Rate***), con **170 reclamos rechazados (`22.37%` *Denial Rate*)**, **`65.39%` *First-Pass Yield***, **`46.71` días** promedio en A/R y **`$101,181.22`** en fuga directa por rechazos. Tras descontar **$255,945.43** de costo clínico directo (`$111,814.81` de margen de contribución, `30.40%`) y **$63,000.00** de gasto fijo asignado (`6` meses), el margen operativo consolidado alcanzó **$48,814.81**.

### 2. Desempeño por Clínica (`dim_facility`)

| Sede (`facility_id`) | Encuentros | Ingreso Esperado | Recaudado | NCR (`%`) | Denial Rate | FPY (`%`) | Días A/R | Fuga por Rechazos | Margen Contribución | Margen Operativo |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`FAC-02` Central Specialty Hub** | `237` | `$197,433.27` | **`$160,213.81`** | `81.15%` | `16.46%` | `69.62%` | **`41.96`** | `$26,019.74` | **`$58,096.31`** | **`$37,096.31`** |
| **`FAC-01` North Metro Clinic** | `186` | `$108,093.92` | `$85,815.72` | `79.39%` | **`15.59%`** | `70.97%` | `43.23` | `$18,687.14` | `$28,831.76` | `$13,831.76` |
| **`FAC-04` West Outpatient Pavilion** | `147` | `$81,851.49` | `$66,592.61` | **`81.36%`** | `15.65%` | **`73.47%`** | `42.50` | `$11,188.15` | `$24,441.13` | `$10,641.13` |
| **`FAC-03` South Urgent & Imaging** | `190` | `$106,215.11` | **`$55,138.10`** | **`51.91%`** | **`41.58%`** | **`48.42%`** | **`59.28`** | **`$45,286.19`** | **`$445.61`** | **`-$12,754.39`** |

- **`FAC-03` (`South Urgent & Imaging`)** concentra el **`44.76%`** (`$45,286.19` / `$101,181.22`) de toda la fuga por rechazos de la red, presenta una tasa de rechazo **2.67×** superior a `FAC-01` (`41.58%` vs. `15.59%`) y opera con pérdida neta de **`-$12,754.39`**.

### 3. Mix de Pagadores (`dim_payer`) y Líneas Clínicas (`dim_service_line`)

| Pagador (`dim_payer`) | Clase | Encuentros | Cargos Brutos | Esperado Neto | Recaudado | NCR (`%`) | Denial Rate | Días A/R | Fuga Rechazos |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`PAY-01` BlueShield Commercial PPO** | `Commercial_PPO` | `185` | `$195,880.00` | `$145,015.00` | **`$123,354.30`** | `85.06%` | `12.97%` | **`31.54`** | `$17,258.32` |
| **`PAY-02` Aetna Enterprise PPO** | `Commercial_PPO` | `151` | `$159,630.00` | `$115,096.03` | `$98,924.05` | **`85.95%`** | **`10.60%`** | `34.21` | `$10,017.04` |
| **`PAY-03` CarePlus Medicare Adv** | `Medicare_Advantage` | `168` | `$169,440.00` | `$103,383.70` | `$76,104.51` | `73.61%` | `20.24%` | `45.94` | `$21,065.29` |
| **`PAY-05` MetroCare Medicaid** | `Medicaid_Managed` | `90` | `$91,260.00` | `$45,522.99` | `$28,334.91` | `62.24%` | `32.22%` | `59.01` | `$15,049.50` |
| **`PAY-04` StateHealth Medicaid** | `Medicaid_Managed` | `101` | `$86,040.00` | `$41,443.90` | `$24,729.73` | `59.67%` | `37.62%` | `63.80` | `$15,529.51` |
| **`PAY-06` Uninsured Self-Pay** | `Self_Pay` | `65` | `$59,680.00` | `$43,132.17` | `$16,312.74` | **`37.82%`** | **`44.62%`** | **`77.32`** | **`$22,261.56`** |

- Los planes **`Commercial_PPO`** (`44.21%` del volumen) aportan el **`60.44%`** (`$222,278.35`) de la recaudación total con `NCR` superior al `85%`, mientras `Medicaid_Managed` cae a `59.67%–62.24%` y `Self_Pay` a `37.82%`.
- Por departamento (`dim_service_line`), **`Diagnostics_Imaging`** (`211` encuentros) registra `64.40%` `NCR`, `31.75%` de rechazo y **`$55,400.30`** de fuga (**`54.75%`** del total), frente a `Orthopedics` (`82.41%` `NCR`, `$46,794.56` de margen), `Cardiology` (`78.18%` `NCR`, `35.54%` margen) y `Primary_Care` (`72.00%` `NCR`).
- **Cuello de botella de Autorización Previa:** Los procedimientos con `requires_prior_auth = 1` (`n = 380`) sufren `26.32%` de rechazo y concentran **`$82,517.74` (`81.55%`)** de la fuga total (vs. `$18,663.48` sin autorización). Por motivo, `Missing_Prior_Auth` representa `58` rechazos (`34.12%` en conteo) pero **`$49,868.91` (`49.29%`)** de la pérdida monetaria, seguido de `Coding_Mismatch` (`68` reclamos, `$24,899.64`), `Eligibility_Expired` (`30`, `$17,139.93`) y `Timely_Filing` (`14`, `$9,272.74`).

### 4. Tendencia Mensual e Inteligencia de Tiempo (`dim_date`)

| Mes | Encuentros | Esperado Neto | Recaudado | Variación MoM | Promedio Móvil 3M | NCR (`%`) | Denial Rate | Fuga Rechazos |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `2026-06` | `95` | `$60,026.23` | `$48,266.23` | `—` | `$48,266.23` | **`80.41%`** | **`16.84%`** | `$10,006.01` |
| `2026-07` | `123` | `$75,319.84` | `$52,403.00` | `+8.57%` | `$50,334.62` | `69.57%` | **`30.08%`** | **`$20,841.48`** |
| `2026-08` | `116` | `$69,782.52` | `$53,885.60` | `+2.83%` | `$51,518.28` | `77.22%` | `18.97%` | `$13,560.03` |
| `2026-09` | `147` | `$98,639.02` | **`$77,208.04`** | **`+43.28%`** | `$61,165.55` | `78.27%` | `24.49%` | `$20,092.26` |
| `2026-10` | `137` | `$91,991.77` | `$71,169.95` | `-7.82%` | `$67,421.20` | `77.37%` | `22.63%` | `$18,686.98` |
| `2026-11` | `142` | `$97,834.41` | `$64,827.42` | `-8.91%` | **`$71,068.47`** | **`66.26%`** | `19.72%` | `$17,994.46` |

- La contracción de `NCR` en noviembre (`66.26%` vs. `77.37%` en octubre) obedece al saldo en `Pending_AR` de cierre de mes y a la mayor presión de rechazos en `Diagnostics_Imaging` durante el Q4.

---

## Visualizaciones Diagnósticas

![Recaudación Neta y Margen Operativo por Clínica](./plots/01_facility_ncr_and_operating_margin.png)

![Desempeño por Aseguradora y Fuga por Motivo de Rechazo](./plots/02_payer_ncr_and_denial_leakage.png)

---

## Recomendaciones Operativas

1. **Compuerta automática de *Prior Authorization* en `FAC-03` y `Diagnostics_Imaging`:** Bloquear la programación de `Contrast MRI Scan` (`SVC-301`) y `Multi-Slice CT Angiography` (`SVC-302`) sin número de autorización vigente y verificación de elegibilidad en tiempo real. Atacar `Missing_Prior_Auth` (`$49,868.91`) y `Eligibility_Expired` (`$17,139.93`) cubre el **`66.23%`** (`$67,008.84`) de toda la fuga por rechazos y permitiría revertir el déficit operativo de `FAC-03` (`-$12,754.39`).
2. **Flujo de asesoría financiera y cobro en punto de servicio para `Self_Pay` (`PAY-06`) y `Medicaid`:** Exigir depósito parcial o inscripción asistida en planes subsidiados antes de procedimientos de alto costo para `PAY-06` (`37.82%` `NCR`, `77.32` días en A/R) e implementar reglas *claim scrubber* previas al envío para reducir `Coding_Mismatch` (`68` reclamos, `$24,899.64`).

---

## Ejecución

- **Tablas Star Schema (`./data/`):** `dim_date.csv` (`183`), `dim_facility.csv` (`4`), `dim_service_line.csv` (`12`), `dim_payer.csv` (`6`), `fact_patient_encounters.csv` (`760`).
- **DDL SQL y Medidas DAX:** `./sql/01_star_schema_ddl.sql` y `./dax/rcm_kpi_measures.dax`.
- **Generador y auditor determinístico (PowerShell 5.1+):** `./bi_star_schema_builder.ps1` (exporta agregados a `./output/`).
- **Pipeline analítico Python (`pandas` + `sqlite3`):** `./run_bi_star_schema.py`.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\bi_star_schema_builder.ps1
```

```bash
python run_bi_star_schema.py
```

**Salida Verificada del Script:**

```text
Star Schema BI validation passed: {'duplicate_encounter_ids': 0, 'orphan_date_keys': 0, 'orphan_facility_ids': 0, 'orphan_service_ids': 0, 'orphan_payer_ids': 0}
Global Net Collection Rate %: 74.51
Total Denial Leakage $: 101181.22
```
