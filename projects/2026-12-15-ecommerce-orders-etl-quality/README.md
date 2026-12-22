# E-Commerce Order & Payment Reconciliation ETL

> **Idioma / Language:** **Español** | [English](./README.en.md)

![Track](https://img.shields.io/badge/track-ETL%20%26%20Data%20Quality-E60012?style=flat)
![Stack](https://img.shields.io/badge/python-Pandas-3776AB?style=flat)
![Sample](https://img.shields.io/badge/sample-780%20synthetic%20raw%20orders-181717?style=flat)

> **Datos y Metodología:** Este ejercicio utiliza un dataset sintético con defectos inyectados de forma controlada (duplicados, fechas mixtas, errores de escala) para practicar limpieza ETL *Bronze → Silver* en Python/Pandas. Las cifras corresponden al escenario simulado y no a transacciones reales de comercio electrónico.

## Contexto del Problema

Las integraciones multicanal de comercio electrónico (`Web`, `Mobile App`, `Marketplace`) suelen ingestar registros con identificadores duplicados, fechas heterogéneas, símbolos monetarios mezclados y valores atípicos extremos que distorsionan la conciliación financiera. Este *pipeline* automatizado audita **780 registros crudos** de órdenes en cinco mercados (`CL`, `MX`, `US`, `AR`, `CO`) para separar anomalías estructurales en cuarentena y producir una tabla *Silver* confiable.

---

## Resultados Cuantitativos (Escenario ETL Simulado)

| Dimensión de Calidad / Métrica | Antes (Raw Bronze) | Después (Clean Silver) | Impacto / Regla Aplicada |
| :--- | :---: | :---: | :--- |
| **Volumen de Registros** | `780` filas | **`636` órdenes** | **`30`** duplicados eliminados + **`114`** registros en cuarentena (`84.80%` retención sobre únicas). |
| **Conciliación Bruta (`USD`)** | `$431,123.24` (sin depurar) | **`$194,982.71`** | Se aislaron **`$210,121.56`** de ingresos fantasma provenientes de `14` *outliers* (`> $1,032.61`, `3× IQR`). |
| **Conciliación Neta (`USD`)** | No conciliable | **`$184,392.23`** | `$10,590.48` en descuentos (`5.43%`), ticket neto promedio de **`$289.92`** y entrega media de **`5.69` días**. |
| **Fechas y Cadenas de Texto** | `196` fechas no-ISO · `210` países no estandarizados | **`0` errores de formato** | `186` fechas convertidas a `YYYY-MM-DD`, `202` países a ISO-2, `127` canales y `144` estatus normalizados. |
| **Imputación Controlada** | `24` canales · `31` descuentos · `51` envíos nulos | **`0` nulos en Silver** | Moda en canal (`24`), `$0.00` en descuento (`31`) y mediana por país en `shipping_days` (`47` en únicas). |
| **Registros en Cuarentena** | Mezclados en reporte operativo | **`114` aislados** | `21` montos nulos, `20` envíos fuera de rango (`<0` o `>60d`), `18` fechas inválidas, `17` emails, `14` *outliers*, `13` montos `<=0`, `9` descuentos `> bruto`, `7` descuentos `<0`. |

---

## Visualizaciones Diagnósticas

![Embudo ETL Bronze a Silver y Causas de Cuarentena](./plots/01_etl_funnel_and_quarantine_reasons.png)

![Ingreso Neto Conciliado por País y Canal](./plots/02_silver_revenue_by_country_channel.png)

---

## Recomendaciones Operativas

1. **Bloqueo en origen de errores de punto decimal y descuentos inválidos:** Implementar validación estricta en el *checkout* y *webhooks* para rechazar órdenes con `gross_amount_usd <= 0`, `discount_usd > gross_amount_usd` o saltos de escala superiores al umbral `3× IQR` (`$1,032.61`), evitando inflar los reportes preliminares en más del **121%**.
2. **Idempotencia por `order_id` y esquema ISO en ingesta:** Aplicar `TRIM()` y restricción `UNIQUE` sobre `order_id` antes de la carga *Bronze -> Silver*, exigiendo fechas `ISO-8601` (`YYYY-MM-DD`) y códigos de país `ISO-3166-1 alpha-2` desde los conectores de `Marketplace`.

---

## Ejecución

- **Dataset crudo:** `./data/raw_ecommerce_orders_2026.csv` (`780` registros × `10` variables)
- **Script ETL:** `./etl_quality_pipeline.py` (genera `./output/clean_orders_2026.csv` y `./output/quarantine_orders_2026.csv`)

```bash
python etl_quality_pipeline.py
```

**Salida Verificada del Script:**

```text
=== ETL & DATA QUALITY AUDIT ===
  raw_rows: 780
  duplicates_removed: 30
  unique_orders_evaluated: 750
  silver_clean_rows: 636
  quarantined_rows: 114
  tukey_3x_iqr_upper_fence_usd: 1031.90

=== SILVER FINANCIAL RECONCILIATION ===
  gross_revenue_usd: 194,982.71
  discount_total_usd: 10,590.48
  net_revenue_usd: 184,392.23
```
