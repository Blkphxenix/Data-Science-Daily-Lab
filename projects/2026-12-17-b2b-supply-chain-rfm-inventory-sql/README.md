# B2B Wholesale Supply Chain Inventory & Account RFM Analytics

> **Idioma / Language:** **Español** | [English](./README.en.md)

![Track](https://img.shields.io/badge/track-Relational%20SQL%20Analytics-E60012?style=flat)
![Stack](https://img.shields.io/badge/SQL%20%7C%20CTEs%20%26%20Window%20Functions-336791?style=flat)
![Sample](https://img.shields.io/badge/sample-545%20simulated%20orders%20%7C%2080%20accounts-181717?style=flat)

> **Datos y Metodología:** Este ejercicio utiliza un esquema relacional sintético de 4 tablas para simular operaciones mayoristas multi-almacén y practicar consultas SQL con `CTEs`, `NTILE(4)`, `LAG()` y `SUM() OVER`. Los resultados pertenecen al escenario simulado y no a registros reales de una empresa distribuidora.

## Contexto del Problema

En operaciones mayoristas B2B multi-almacén, los quiebres de inventario (*stockouts*) no solo generan pérdida inmediata de facturación por unidades en *backorder*, sino que erosionan la retención de cuentas recurrentes cuando afectan de forma reiterada a líneas críticas. Este caso modela un esquema relacional normalizado (`3` tablas de dimensión y `1` tabla de hechos con **545 órdenes** entre `2026-06-01` y `2026-11-30`, **80 cuentas corporativas**, **20 SKUs** y **4 centros de distribución**) y aplica consultas SQL con `CTEs`, `NTILE(4)`, `LAG()`, `RANK()` y sumas acumuladas `SUM() OVER` para diagnosticar concentración de valor RFM, retención por cohorte y cuellos de botella de cumplimiento.

---

## Arquitectura Relacional

```text
dim_warehouses (4) ──┐
dim_products (20)  ──┼──► fact_wholesale_orders (545)
dim_accounts (80)  ──┘
```

- **DDL (`./sql/01_schema_ddl.sql`):** Claves primarias y foráneas, restricciones `CHECK` sobre precios, márgenes y estados (`Fulfilled`, `Partial_Fill`, `Backordered`), e índices compuestos sobre `(order_date, warehouse_id)`, `(account_id, order_date)` y `(sku_id, stockout_flag)`.
- **Corte de referencia RFM:** `2026-12-01` (`julianday('2026-12-01') - julianday(MAX(order_date))`).

---

## Resultados Cuantitativos (Escenario Simulado)

### 1. KPIs Globales y Segmentación RFM (`NTILE(4)`)

Sobre **18,407 unidades ordenadas** se despacharon **17,312** (**94.05%** de *fill rate* global y **1,095** unidades en *backorder*), generando **$2,117,701.00** de ingreso neto (margen bruto **40.59%**) frente a **$2,278,904.00** brutos —una pérdida directa de **$161,203.00** por quiebres de stock en **82 órdenes** (**15.05%** de incidencia; *OTIF* global **75.78%**).

| Segmento RFM | Cuentas (`%`) | Ingreso Neto (`%`) | Recencia Media | Frecuencia Media | Monetario Medio | Stockout Rate | Cuota `WH-SUR` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`Champions`** | `17` (`21.25%`) | **`$984,580.00`** (`46.49%`) | `6.1 días` | `13.00` | `$57,916.47` | **`9.50%`** | `11.31%` |
| **`Loyal_Accounts`** | `22` (`27.50%`) | **`$725,578.00`** (`34.26%`) | `19.2 días` | `7.95` | `$32,980.82` | `15.43%` | `20.00%` |
| **`At_Risk`** | `12` (`15.00%`) | `$244,263.00` (`11.53%`) | `61.8 días` | `5.75` | `$20,355.25` | `17.39%` | `26.09%` |
| **`Hibernating`** | `29` (`36.25%`) | `$163,280.00` (`7.71%`) | `105.9 días` | `2.76` | `$5,630.34` | **`27.50%`** | **`30.00%`** |

- Los segmentos **`Champions`** y **`Loyal_Accounts`** (`48.75%` de las cuentas) concentran el **`80.75%`** (**`$1,710,158.00`**) del ingreso neto.
- Las cuentas **`Hibernating`** y **`At_Risk`** estuvieron expuestas a tasas de quiebre de stock de **`27.50%`** (**2.89×** frente a `Champions`) y **`17.39%`**, respectivamente, impulsadas por una mayor dependencia del centro `WH-SUR`.

### 2. Desempeño por Centro de Distribución y Categoría

| Almacén | Región | Órdenes | Fill Rate | Stockouts (`%`) | OTIF | Lead Time Medio | Ingreso Neto | Ingreso Perdido (`% Total`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`WH-SUR` (`Cancun South`)** | `South` | `102` | **`87.18%`** | `35` (**`34.31%`**) | **`26.47%`** | **`6.13 días`** | `$331,741.00` | **`$68,350.00`** (**`42.40%`**) |
| **`WH-CEN` (`CDMX Central`)** | `Central` | `174` | `95.05%` | `19` (`10.92%`) | `83.33%` | `3.88 días` | `$640,713.00` | `$31,479.00` (`19.53%`) |
| **`WH-OCC` (`Guadalajara West`)** | `West` | `142` | `95.38%` | `16` (`11.27%`) | `88.73%` | `3.52 días` | `$587,750.00` | `$31,258.00` (`19.39%`) |
| **`WH-NOR` (`Monterrey Hub`)** | `North` | `127` | **`96.34%`** | `12` (**`9.45%`**) | **`90.55%`** | **`2.83 días`** | `$557,497.00` | `$30,116.00` (`18.68%`) |

- **`WH-SUR`** atiende solo el `18.72%` de las órdenes (`102/545`), pero acumula el **`42.40%`** (**`$68,350.00`**) del ingreso perdido y una tasa de *stockout* **3.63×** superior a `WH-NOR` (`34.31%` vs. `9.45%`).
- Por categoría, **`Automation_Sensors`** (`211` órdenes, `$1,085,683.00` netos) concentra el **`63.96%`** (**`$103,101.00`**) del ingreso perdido con `19.43%` de quiebres, seguida de `Industrial_Hardware` (`$31,221.00`, `19.37%`), `Cold_Chain_Packaging` (`$15,502.00`, `9.62%`) y `Safety_PPE` (`$11,379.00`, `7.06%`).

### 3. Pareto ABC de SKUs, Retención por Cohorte y Tendencia Mensual (`LAG`)

En la clasificación ABC acumulada sobre los `20` SKUs, **`10` SKUs Clase A** aportan el **`77.35%`** (`$1,637,958.00`) del ingreso neto (`6` Clase B: `16.40%`; `4` Clase C: `6.25%`). Los **5 SKUs con mayor ingreso perdido** pertenecen todos a **Clase A** y explican el **`69.91%`** (`$112,695.00`) de toda la pérdida por desabasto:

| Rank | SKU | Categoría | Órdenes | Stockout Rate | Backorder Units | Ingreso Neto | Ingreso Perdido | Clase ABC |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `1` | **`SKU-403` (`Industrial RFID Gateway Reader`)** | `Automation_Sensors` | `41` | **`31.71%`** | `120` | `$296,280.00` | **`$43,200.00`** | `A` |
| `2` | **`SKU-404` (`LoRaWAN Temp Humidity Node`)** | `Automation_Sensors` | `45` | `20.00%` | `191` | `$206,787.00` | **`$24,639.00`** | `A` |
| `3` | **`SKU-405` (`Optical Conveyor Photoeye`)** | `Automation_Sensors` | `49` | `20.41%` | `171` | `$171,856.00` | `$15,732.00` | `A` |
| `4` | **`SKU-105` (`Pneumatic Coupling Manifold`)** | `Industrial_Hardware` | `30` | `20.00%` | `99` | `$133,224.00` | `$15,444.00` | `A` |
| `5` | **`SKU-401` (`PLC Vibration Telemetry Sensor`)** | `Automation_Sensors` | `41` | `12.20%` | `48` | `$249,660.00` | `$13,680.00` | `A` |

| Mes | Órdenes | Cuentas Activas | Ingreso Neto | Variación MoM (`LAG`) | Promedio Móvil 3M | Fill Rate | Ingreso Perdido |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `2026-06` | `72` | `37` | `$234,005.00` | `—` | `$234,005.00` | `90.38%` | `$28,790.00` |
| `2026-07` | `110` | `56` | `$360,728.00` | `+54.15%` | `$297,366.50` | `96.42%` | `$16,837.00` |
| `2026-08` | `107` | `61` | `$402,787.00` | `+11.66%` | `$332,506.67` | `93.33%` | `$37,929.00` |
| `2026-09` | `102` | `59` | `$416,519.00` | `+3.41%` | `$393,344.67` | `95.53%` | `$25,035.00` |
| `2026-10` | `79` | `46` | `$365,320.00` | **`-12.29%`** | `$394,875.33` | `93.53%` | `$23,162.00` |
| `2026-11` | `75` | `38` | `$338,342.00` | **`-7.38%`** | `$373,393.67` | `93.15%` | `$29,450.00` |

- **Retención por cohorte:** La cohorte `2026-06` (`n=37`) retuvo **`54.05%`** (`20` cuentas) en `M5`, mientras que `2026-07` (`n=27`) cayó a **`33.33%`** (`9` cuentas) en `M4` y `2026-08` (`n=16`) mantuvo **`56.25%`** (`9` cuentas) en `M3`, explicando la contracción de ingresos en octubre (`-12.29%`) y noviembre (`-7.38%`).

---

## Visualizaciones Diagnósticas

![Segmentos RFM e Ingreso Perdido por Almacén](./plots/01_rfm_segments_and_warehouse_loss.png)

![Pareto de Pérdida por SKU y Tendencia Mensual](./plots/02_sku_stockout_pareto_and_monthly_trend.png)

---

## Recomendaciones Operativas

1. **Rebalanceo de inventario de seguridad hacia `WH-SUR` para `Automation_Sensors`:** Aumentar el stock de seguridad en `Cancun South` específicamente para `SKU-403`, `SKU-404` y `SKU-405` (y habilitar *cross-docking* desde `WH-CEN` cuando la cobertura baje de 7 días). Resolver estos 3 SKUs cubre el **`51.84%`** (`$83,571.00`) de la pérdida total por desabasto.
2. **Campaña de reactivación priorizada en las 12 cuentas `At_Risk` (`$244,263.00` históricos):** Asignar prioridad de asignación de inventario (*allocated fill*) desde `WH-NOR`/`WH-CEN` y acuerdos de nivel de entrega (`OTIF >= 90%`) para recuperar cuentas con recencia media de `61.8` días antes de que pasen a `Hibernating`.

---

## Ejecución

- **Datasets normalizados:** `./data/dim_warehouses.csv`, `./data/dim_products.csv`, `./data/dim_accounts.csv`, `./data/fact_wholesale_orders_2026.csv`
- **Scripts SQL:** `./sql/01_schema_ddl.sql`, `./sql/02_rfm_retention_analytics.sql`, `./sql/03_inventory_fillrate_window_analytics.sql`
- **Runner SQLite (Python stdlib):** `./run_sql_analytics.py` (exporta artefactos en `./output/`)

```bash
python run_sql_analytics.py
```

**Salida Verificada del Script:**

```json
{
  "total_orders": 545,
  "total_accounts": 80,
  "gross_revenue": 2278904.0,
  "net_revenue": 2117701.0,
  "lost_revenue": 161203.0,
  "gross_margin_pct": 40.59,
  "fill_rate_pct": 94.05,
  "stockout_rate_pct": 15.05,
  "otif_rate_pct": 75.78
}
```
