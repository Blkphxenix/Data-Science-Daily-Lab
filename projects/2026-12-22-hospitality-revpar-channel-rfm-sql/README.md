# Hospitality Revenue Management, Channel Net Yield & Guest RFM Analytics

> **Idioma / Language:** **Español** | [English](./README.en.md)

![Track](https://img.shields.io/badge/track-Relational%20SQL%20Analytics-E60012?style=flat)
![Stack](https://img.shields.io/badge/SQL%20%7C%20CTEs%20%26%20Window%20Functions-336791?style=flat)
![Sample](https://img.shields.io/badge/sample-720%20simulated%20bookings%20%7C%205%20properties-181717?style=flat)

> **Datos y Metodología:** Este ejercicio utiliza un esquema relacional sintético de 4 tablas para simular reservas hoteleras multi-canal y practicar consultas SQL analíticas (`CTEs`, `NTILE(4)`, `LAG()`, `SUM() OVER`). Los resultados pertenecen al escenario simulado y no a registros reales de una cadena hotelera.

## Contexto del Problema

En cadenas hoteleras multi-propiedad, medir únicamente ingresos brutos reservados oculta dos fugas críticas de rentabilidad: las cancelaciones tardías bajo políticas flexibles de OTAs y el costo de comisiones (`18%–21%`) sobre estadías completadas. Este caso modela un esquema relacional normalizado (`3` tablas de dimensión y `1` tabla de hechos con **720 reservas** entre `2026-06-01` y `2026-11-30`, **120 huéspedes/cuentas**, **5 propiedades** con `850` habitaciones y **5 canales de distribución**) y aplica consultas SQL analíticas con `CTEs`, `NTILE(4)`, `RANK()`, `LAG()` y ventanas acumuladas `SUM() OVER` para diagnosticar rendimiento neto por canal, segmentación RFM de huéspedes y focos Pareto de fuga de ingresos.

---

## Arquitectura Relacional

```text
dim_properties (5) ──┐
dim_channels (5)   ──┼──► fact_reservations (720)
dim_guests (120)   ──┘
```

- **DDL (`./sql/01_schema_ddl.sql`):** Claves primarias y foráneas (`0` registros huérfanos verificados vía `PRAGMA foreign_key_check`), restricciones `CHECK` sobre tarifas, comisiones y estados (`Checked_Out`, `Cancelled`, `No_Show`), e índices compuestos sobre `(checkin_date, property_id)`, `(guest_id, checkin_date)` y `(channel_id, reservation_status)`.
- **Corte de referencia RFM:** `2026-12-01` (`julianday('2026-12-01') - julianday(MAX(checkin_date))` sobre estadías `Checked_Out`).

---

## Resultados Cuantitativos (Escenario Simulado)

### 1. KPIs Globales y Segmentación RFM (`NTILE(4)`)

Sobre **720 reservas** (`$450,264.94` brutos reservados), se completaron **578 estadías** (`2,129` noches-habitación realizadas), mientras que **113 cancelaciones** y **29 no-shows** elevaron la tasa combinada de pérdida a **19.72%**. El ingreso realizado ascendió a **$346,379.30** en habitaciones más **$54,483.22** en consumos auxiliares, descontando **$36,865.35** en comisiones para un **ingreso neto de $363,997.17** (**80.84%** de captura neta frente a lo reservado; NPS promedio **8.14**). La fuga total (cancelaciones por **$103,885.64** + comisiones) suma **$140,750.99**.

| Segmento RFM | Huéspedes (`%`) | Ingreso Neto (`%`) | Recencia Media | Estadías Medias | Monetario Medio | Tasa Cancelación | Cuota OTA |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`Loyal_Guests`** | `34` (`28.33%`) | **`$127,190.17`** (`34.94%`) | `25.9 días` | `6.56` | `$3,740.89` | `18.32%` | `35.16%` |
| **`Champions`** | `22` (`18.33%`) | **`$123,452.46`** (`33.92%`) | `8.9 días` | `7.82` | `$5,611.48` | `20.00%` | `42.79%` |
| **`At_Risk`** | `20` (`16.67%`) | `$68,278.86` (`18.76%`) | `89.7 días` | `4.35` | `$3,413.94` | `15.53%` | **`59.22%`** |
| **`Hibernating`** | `44` (`36.67%`) | `$45,075.68` (`12.38%`) | `102.8 días` | `2.18` | `$1,024.45` | **`25.58%`** | `53.49%` |

- Los segmentos **`Loyal_Guests`** y **`Champions`** (`46.67%` de los huéspedes) generan el **`68.86%`** (**`$250,642.63`**) del ingreso neto total.
- Las cuentas **`At_Risk`** y **`Hibernating`** muestran la mayor dependencia de OTAs (**`59.22%`** y **`53.49%`** de sus reservas), y **`Hibernating`** registra la tasa de cancelación más alta (**`25.58%`**).

### 2. Rendimiento Neto por Canal y Desempeño por Propiedad

| Canal | Grupo | Comisión | Reservas | Cancelación | Captura Neta vs. Reservado | Ingreso Neto (`%`) | Pérdida Cancel. (`%`) | NPS Medio |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`CH-WEB` (`Direct Web & App`)** | `Direct` | `2.50%` | `164` | `10.98%` | **`102.70%`** | **`$98,961.79`** (`27.19%`) | `$10,032.33` (`9.66%`) | `8.63` |
| **`CH-OTA1` (`Booking.com OTA`)** | `OTA` | `18.00%` | `200` | `29.00%` | `68.01%` | `$94,041.78` (`25.84%`) | **`$41,575.73`** (`40.02%`) | `7.65` |
| **`CH-CORP` (`Corporate Contract`)** | `B2B_Direct` | `0.00%` | `151` | **`7.95%`** | **`105.95%`** | `$68,587.22` (`18.84%`) | `$4,714.63` (`4.54%`) | **`8.65`** |
| **`CH-OTA2` (`Expedia Group OTA`)** | `OTA` | `21.00%` | `118` | **`33.05%`** | **`57.64%`** | `$54,451.66` (`14.96%`) | **`$37,439.53`** (`36.04%`) | `7.62` |
| **`CH-GDS` (`Travel Agency GDS`)** | `Agency` | `11.50%` | `87` | `17.24%` | `84.99%` | `$47,954.72` (`13.17%`) | `$10,123.42` (`9.74%`) | `7.68` |

- Los canales directos (`CH-WEB` y `CH-CORP`) superan el `100%` de captura neta frente al bruto reservado gracias a ingresos auxiliares y bajas cancelaciones (`7.95%–10.98%`), mientras que **`CH-OTA2`** solo retiene **`57.64%`** y **`CH-OTA1`** **`68.01%`**. En conjunto, ambas OTAs concentran el **`76.06%`** (`$79,015.26`) de las pérdidas por cancelación y el **`79.70%`** (`$29,382.87`) de las comisiones.

| Rank | Propiedad | Región | Reservas | Cancelación | Noches Realizadas | ADR Realizado | Ingreso Neto | Fuga Total (`%`) | Cuota OTA |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `1` | **`PROP-CUN` (`Cancun Coral Resort`)** | `South` | `185` | **`29.19%`** | `673` | `$237.01` | **`$171,325.92`** | **`62.70%`** (`$88,256.43`) | **`64.32%`** |
| `2` | **`PROP-GDL` (`Guadalajara Suites`)** | `West` | `131` | `21.37%` | `634` | `$113.74` | `$73,293.19` | `18.47%` (`$26,000.26`) | `38.93%` |
| `3` | **`PROP-CDX` (`CDMX Reforma Business`)** | `Central` | `185` | `14.05%` | `419` | `$149.60` | `$65,970.80` | `10.98%` (`$15,447.52`) | `37.84%` |
| `4` | **`PROP-MTY` (`Monterrey Industrial Hub`)** | `North` | `112` | **`8.93%`** | `287` | `$139.07` | `$41,516.82` | `4.07%` (`$5,725.47`) | `30.36%` |
| `5` | **`PROP-AIR` (`AICM Airport Transit`)** | `Central` | `107` | `22.43%` | `116` | `$104.89` | `$11,890.44` | `3.78%` (`$5,321.31`) | `41.12%` |

### 3. Pareto Propiedad × Canal, Ventanas de Anticipación y Tendencia Mensual (`LAG`)

- **Pareto de fuga (`SUM() OVER`):** Los 2 primeros cruces (`PROP-CUN | CH-OTA2` con `$36,591.97` y `38.46%` de cancelación; `PROP-CUN | CH-OTA1` con `$35,869.21` y `35.82%` de cancelación) explican el **`51.48%`** (`$72,461.18`) de toda la fuga del portafolio. Los **6 primeros pares** (todos Clase `A`) acumulan el **`75.73%`** (`$106,594.10`).
- **Riesgo por anticipación de reserva:** Las reservas con `>= 30 días` de anticipación (`n=159`, `63.52%` OTA) registran **`28.93%`** de cancelación (`$39,832.39` perdidos), frente a **`18.37%`** en `8–29 días` (`n=294`) y **`15.73%`** en `0–7 días` (`n=267`).
- **Retención por cohorte:** La cohorte `2026-06` (`n=51`) retuvo **`37.25%`** (`19` huéspedes) en `M5`, `2026-07` (`n=32`) retuvo **`40.63%`** (`13`) en `M4` y `2026-08` (`n=37`) mantuvo **`45.95%`** (`17`) en `M3`.

| Mes | Reservas | Estadías | Huéspedes Activos | Ingreso Neto | Variación MoM (`LAG`) | Promedio Móvil 3M | Cancelación | Pérdida Cancel. |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `2026-06` | `79` | `75` | `51` | `$48,265.30` | `—` | `$48,265.30` | `5.06%` | `$650.29` |
| `2026-07` | `93` | `74` | `50` | `$50,422.29` | `+4.47%` | `$49,343.79` | `20.43%` | `$11,902.95` |
| `2026-08` | `158` | `131` | `81` | **`$87,322.48`** | `+73.18%` | `$62,003.36` | `17.09%` | `$23,799.09` |
| `2026-09` | `142` | `106` | `58` | `$63,288.56` | **`-27.52%`** | `$67,011.11` | **`25.35%`** | `$31,140.53` |
| `2026-10` | `135` | `101` | `54` | `$57,711.62` | `-8.81%` | `$69,440.89` | `25.19%` | `$23,376.77` |
| `2026-11` | `113` | `91` | `49` | `$56,986.92` | `-1.26%` | `$59,329.03` | `19.47%` | `$13,016.01` |

---

## Visualizaciones Diagnósticas

![Segmentos RFM e Ingreso Neto vs Fuga por Canal](./plots/01_rfm_segments_and_channel_yield.png)

![Pareto de Fuga Propiedad-Canal y Tendencia Mensual](./plots/02_property_leakage_pareto_and_monthly_trend.png)

---

## Recomendaciones Operativas

1. **Restringir cancelación gratuita en `PROP-CUN` para reservas OTA `>= 30 días`:** Exigir depósito de 1 noche no reembolsable en ventanas `30+ días` para `CH-OTA1` y `CH-OTA2` en `Cancun Coral Resort`, donde el cruce concentra el **`51.48%`** (`$72,461.18`) de la fuga total del portafolio.
2. **Migración de huéspedes `At_Risk` y `Champions` con alta exposición OTA hacia `CH-WEB`:** Ofrecer beneficios directos (crédito en consumos auxiliares o *late checkout*, donde `CH-WEB` ya alcanza `8.63` de NPS y `102.70%` de captura neta) para capturar el `59.22%` de demanda OTA del segmento `At_Risk` y reducir la erosión por comisiones de `18%–21%`.

---

## Ejecución

- **Datasets normalizados:** `./data/dim_properties.csv`, `./data/dim_channels.csv`, `./data/dim_guests.csv`, `./data/fact_reservations_2026.csv`
- **Scripts SQL:** `./sql/01_schema_ddl.sql`, `./sql/02_guest_rfm_and_cohort_retention.sql`, `./sql/03_channel_yield_and_property_inventory.sql`
- **Generador determinístico y runner SQLite:** `./generate_data.py`, `./run_sql_analytics.py` (exporta tablas verificadas en `./output/`)

```bash
python run_sql_analytics.py
```

**Salida Verificada del Script:**

```json
{
  "total_bookings": 720,
  "completed_stays": 578,
  "cancellation_rate_pct": 19.72,
  "booked_gross_revenue": 450264.94,
  "commission_cost": 36865.35,
  "net_revenue": 363997.17,
  "total_leakage_usd": 140750.99,
  "net_capture_vs_booked_pct": 80.84
}
```
