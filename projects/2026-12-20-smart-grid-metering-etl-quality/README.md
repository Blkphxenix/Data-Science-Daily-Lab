# Smart-Grid Commercial Energy Metering & Tariff Billing ETL

> **Idioma / Language:** **Español** | [English](./README.en.md)

![Track](https://img.shields.io/badge/track-ETL%20%26%20Data%20Quality-E60012?style=flat)
![Stack](https://img.shields.io/badge/python-Pandas-3776AB?style=flat)
![Sample](https://img.shields.io/badge/sample-840%20synthetic%20readings-181717?style=flat)

> **Datos y Metodología:** Este ejercicio utiliza lecturas AMI generadas sintéticamente con anomalías controladas (reintentos duplicados, unidades en texto y picos de multiplicador) para practicar limpieza ETL *Bronze → Silver* en Python/Pandas. Las cifras corresponden a la simulación y no a facturación eléctrica real.

## Contexto del Problema

Las redes de medición inteligente (*Advanced Metering Infrastructure*, AMI) reciben lecturas periódicas desde pasarelas distribuidas que frecuentemente introducen reintentos duplicados, formatos de fecha mixtos, unidades incrustadas (`kWh`, `$`), códigos de medidor sin normalizar y picos extremos provocados por fallos de multiplicador en *firmware*. Este *pipeline* automatizado audita **840 lecturas crudas** de medidores comerciales, industriales y municipales en cuatro zonas de red (`North`, `Center`, `South`, `East`) para aislar anomalías en cuarentena y construir una capa *Silver* apta para facturación.

---

## Resultados Cuantitativos (Escenario ETL Simulado)

| Dimensión de Calidad / Métrica | Antes (Raw Bronze) | Después (Clean Silver) | Impacto / Regla Aplicada |
| :--- | :---: | :---: | :--- |
| **Volumen de Registros** | `840` filas | **`659` lecturas** | **`40`** duplicados por reintento eliminados + **`141`** registros aislados en cuarentena (`82.38%` retención sobre `800` únicas). |
| **Conciliación Energética (`kWh`)** | `2,585,492.41` (sin depurar) | **`1,375,185.07 kWh`** | Se filtraron **`16`** *outliers* extremos (`> 9,421.66 kWh`, umbral `3× IQR`) y `34` lecturas nulas o `<= 0`. |
| **Facturación Bruta y Neta (`USD`)** | `$382,850.06` (bruto inflado) | **`$199,343.80` brutos · `$194,915.91` netos** | Se aislaron **`$137,143.87`** en cargos fantasma por *outliers* (`92.06%` de sobreestimación en Bronze); `$4,427.89` en créditos (`2.22%`), ticket neto medio de **`$295.78`**. |
| **Estandarización de Esquema** | `195` fechas no-ISO · `256` unidades/monedas | **`0` errores de formato** | `195` fechas a `YYYY-MM-DD`, `193` regiones, `160` segmentos, `124` estatus, `121` códigos `MTR-XXXXX` y `256` cadenas con `kWh`/`$`/`,` limpiadas. |
| **Imputación Controlada** | `26` segmentos · `34` créditos · `46` PF nulos | **`0` nulos en Silver** | Moda (`Commercial`) en segmento (`26`), `$0.00` en crédito (`34`) y mediana válida por segmento en `power_factor` (`46`). |
| **Registros en Cuarentena** | Mezclados en reporte operativo | **`141` aislados** | `20` `kWh` nulos, `18` fechas inválidas, `18` `power_factor` fuera de `[0.55, 1.00]`, `16` *outliers* `> 3× IQR`, `14` `kWh <= 0`, `14` medidores inválidos, `10` regiones desconocidas, `14` cargos inválidos/nulos, `17` créditos negativos o mayores al bruto. |
| **Perfil Operativo Silver** | Sin visibilidad confiable | **`PF 0.917` medio · `76` alertas (<0.85)** | `Industrial` (`24.58%` de lecturas) aporta **`48.29%`** (`$94,134.07`) del neto con `PF 0.857`; `North` lidera facturación (`$63,567.05`, `444.44 MWh`, `15.58%` bajo PF). |

---

## Visualizaciones Diagnósticas

![Embudo ETL Bronze a Silver y Causas de Cuarentena](./plots/01_etl_funnel_and_quarantine_reasons.png)

![Facturación Neta Conciliada por Región y Segmento](./plots/02_silver_energy_billing_by_region_tier.png)

---

## Recomendaciones Operativas

1. **Bloqueo en pasarela AMI de multiplicadores anómalos (`> 9,421.66 kWh`) y `kWh <= 0`:** Configurar reglas de validación automática en el colector *Bronze* para enviar a cuarentena lecturas que superen `3× IQR` o presenten *rollover* negativo antes de emitir pre-facturas, evitando inflar la cartera bruta en **`$137,143.87`** de ingresos fantasma.
2. **Idempotencia por `reading_id` y campaña de corrección de factor de potencia en `North` / `Industrial`:** Exigir `TRIM()` + clave única sobre `reading_id` en la ingesta para absorber reintentos (`4.76%` de la carga cruda) y priorizar auditorías de bancos de capacitores en clientes `Industrial` (`PF 0.857` medio) y la zona `North` (`15.58%` de lecturas con `PF < 0.85`).

---

## Ejecución

- **Dataset crudo:** `./data/raw_smart_meter_readings_2026.csv` (`840` registros × `10` variables)
- **Script ETL:** `./etl_smart_grid_pipeline.py` (genera `./output/clean_smart_meter_readings_2026.csv` y `./output/quarantine_smart_meter_readings_2026.csv`)

```bash
python etl_smart_grid_pipeline.py
```

**Salida Verificada del Script:**

```text
=== SMART-GRID ETL & DATA QUALITY AUDIT ===
  raw_rows: 840
  duplicates_removed: 40
  silver_clean_rows: 659
  quarantined_rows: 141
  tukey_3x_iqr_kwh_upper_fence: 9421.66
  silver_net_usd: 194,915.91
```
