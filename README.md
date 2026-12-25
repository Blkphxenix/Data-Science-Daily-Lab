# Data Science Daily Lab

> **Idioma / Language:** **Español** | [English](./README.en.md)

![Status](https://img.shields.io/badge/estado-en%20pausa-F59E0B?style=flat)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat)
![PowerShell](https://img.shields.io/badge/powershell-5.1%2B-5391FE?style=flat)
![SQL](https://img.shields.io/badge/SQL-SQLite%20%7C%20T--SQL-336791?style=flat)
![License](https://img.shields.io/badge/license-MIT-E60012?style=flat)

> **Estado del repositorio — En pausa:** Este laboratorio completó su primera serie de **11 casos prácticos** y se encuentra **temporalmente en pausa** mientras concentro el desarrollo activo en proyectos de mayor alcance como la librería en Python [`xlclean`](https://github.com/Blkphxenix/xlclean) y [`PowerBI-SQL-Analytics-Lab`](https://github.com/Blkphxenix/PowerBI-SQL-Analytics-Lab).

Cuaderno de práctica técnica desarrollado por **Julián E. De La Cruz (`@Blkphxenix`)**, egresado de **Analítica y Ciencia de Datos (ITLA)**.

> **Nota sobre los datos y la metodología:** Este repositorio es un **laboratorio de práctica estructurada**, no una colección de consultorías corporativas reales. Cada carpeta utiliza un dataset sintético controlado (fijado por semilla determinística, `545–840` filas) diseñado para inyectar problemas concretos de calidad y modelado (duplicados por reintento, fechas mixtas, errores de punto decimal, llaves foráneas y desbalance de clases). Todas las cifras de las tablas salen directamente de ejecutar el script validador de cada carpeta (`python <script>.py`).
> - Para ver un análisis sobre un **dataset público real (+30,000 registros)**: [`Anime-Data-Analysis`](https://github.com/Blkphxenix/Anime-Data-Analysis).
> - Para ver **desarrollo de librería en Python con `pytest` y CI**: [`xlclean`](https://github.com/Blkphxenix/xlclean).
> - Para ver **modelado Star Schema, medidas DAX, Power Query (`M`) y T-SQL**: [`PowerBI-SQL-Analytics-Lab`](https://github.com/Blkphxenix/PowerBI-SQL-Analytics-Lab).

---

## Cómo Construí los Análisis y Problemas Reales que Resolví

1. **Outliers por desplazamiento decimal antes de imputar (`Casos 02 y 08 — ETL`):** Al limpiar órdenes y lecturas de medidores con símbolos mezclados (`$`, `kWh`, comas) y formatos de fecha distintos (`DD/MM/YYYY` vs `YYYY-MM-DD`), calcular promedios sobre la tabla cruda inflaba los totales más de un `90%`. La solución fue aplicar primero deduplicación por llave primaria, aislar filas rotas y valores `> 3× IQR` en un archivo `quarantine_*.csv` auditable, e imputar nulos usando medianas por país/segmento únicamente sobre la tabla limpia (*Silver*).
2. **Umbral `0.50` por defecto en riesgo crediticio (`Caso 05 — ML`):** En `Scikit-Learn`, cortar `predict_proba()` en `0.50` daba buena precisión aparente pero dejaba pasar préstamos grandes en *default* (donde perder `65%` del capital pesa mucho más que ganar `14%` de interés). Evaluar una matriz de costo-beneficio en dólares movió el punto de corte a `t = 0.25` y redujo la pérdida en el set de prueba en un `40%`.
3. **Multiplicación de gastos fijos (*fan-out*) en cruces `1:*` (`Casos 04 y 06 — SQL / BI`):** Cruzar costos fijos mensuales de sedes con tablas de hechos transaccionales duplicaba el gasto fijo en cada fila. Lo resolví pre-agregando al grano de sede/mes mediante `CTEs` en SQLite y validando `0` llaves huérfanas antes de calcular cuartiles `NTILE(4)` y variaciones `LAG()`.

---

## Muestra Visual de Resultados

![Embudo ETL Bronze a Silver y Causas de Cuarentena](./projects/2026-12-15-ecommerce-orders-etl-quality/plots/01_etl_funnel_and_quarantine_reasons.png)

![Curvas ROC y Optimización Económica de Umbral Crediticio](./projects/2026-12-17-fintech-credit-default-risk-ml/plots/01_roc_curves_and_threshold_profit.png)

---

## Catálogo de Prácticas (11 Escenarios Simulados Completados)

| # | Fecha | Caso Práctico | Área | Herramientas | Qué se practicó y resultado simulado |
| :-: | :---: | :--- | :---: | :--- | :--- |
| **01** | `2026-12-14` | [B2B SaaS Customer Churn & Revenue Retention EDA](./projects/2026-12-14-saas-customer-churn-eda/) | `EDA` | `Python` · `Pandas` | En una cohorte SaaS simulada (`n=600`), se modeló retención por ciclo de facturación y uso: planes mensuales mostraron `36.6%` de churn simulado vs `12.3%` anual, bajando a `22.7%` sobre `45%` de adopción. |
| **02** | `2026-12-15` | [E-Commerce Order & Payment Reconciliation ETL](./projects/2026-12-15-ecommerce-orders-etl-quality/) | `ETL` | `Python` · `Pandas` | Pipeline *Bronze → Silver* sobre `780` órdenes crudas sintéticas: depuración de `30` duplicados, normalización ISO de fechas/países y cuarentena de `114` filas rotas u *outliers* (`3× IQR`). |
| **03** | `2026-12-16` | [Hybrid Server Fleet Telemetry & ITSM SLA Diagnostics](./projects/2026-12-16-hybrid-server-telemetry-itsm-sla/) | `IT` | `PowerShell` · `Python` | Diagnóstico sobre `650` incidentes simulados en `16` hosts: cruce entre rezago de parches (`78.5%` de breach SLA simulado en `Outdated_Critical`) y latencia WAN en `onprem-dc2`. |
| **04** | `2026-12-17` | [B2B Wholesale Supply Chain Inventory & Account RFM Analytics](./projects/2026-12-17-b2b-supply-chain-rfm-inventory-sql/) | `SQL` | `SQL` · `Python` | Esquema relacional simulado de 4 tablas (`545` órdenes): segmentación RFM con `NTILE(4)`, Pareto ABC de desabasto con `SUM() OVER` y variación mensual con `LAG()`. |
| **05** | `2026-12-17` | [FinTech Credit Default Risk Scoring & Threshold Optimization ML](./projects/2026-12-17-fintech-credit-default-risk-ml/) | `ML` | `Scikit-Learn` · `PowerShell` | Sobre `800` solicitudes sintéticas (`0.859 ROC-AUC`), simuló una reducción del `40.11%` en pérdida crediticia modelada al calibrar el umbral de clasificación de `t=0.50` a `t=0.25`. |
| **06** | `2026-12-18` | [Healthcare Outpatient Revenue Cycle & Payer Mix Star Schema BI](./projects/2026-12-18-healthcare-rcm-star-schema-bi/) | `BI` | `Star Schema` · `DAX` · `SQL` | Modelo estrella de 5 tablas (`760` reclamos simulados) y medidas DAX para modelar tasa de cobro neto (`74.5%`) y fuga simulada por falta de autorización previa. |
| **07** | `2026-12-19` | [EdTech Cohort Completion & Early Engagement EDA](./projects/2026-12-19-edtech-cohort-completion-eda/) | `EDA` | `Python` · `Pandas` | Análisis de cohortes trimestrales sobre `720` alumnos simulados: cuantificación del umbral de activación temprana (`>=4` sesiones en 14 días) sobre graduación y reembolsos modelados. |
| **08** | `2026-12-20` | [Smart-Grid Commercial Energy Metering & Tariff Billing ETL](./projects/2026-12-20-smart-grid-metering-etl-quality/) | `ETL` | `Python` · `Pandas` | Limpieza sobre `840` lecturas AMI sintéticas: extracción de unidades (`kWh`/`$`), descarte de `40` reintentos duplicados, cuarentena de *outliers* de multiplicador e imputación de factor de potencia. |
| **09** | `2026-12-21` | [Active Directory, VPN & Bastion Auth Log Anomaly Audit](./projects/2026-12-21-ad-vpn-auth-log-anomaly-audit/) | `IT` | `PowerShell` · `Python` | Auditoría sobre `760` eventos SIEM simulados: reglas de detección para *legacy MFA bypass*, ráfagas de fuerza bruta, viaje imposible (`>850 km/h`) y tiempos de contención SLA. |
| **10** | `2026-12-22` | [Hospitality Revenue Management, Channel Net Yield & Guest RFM Analytics](./projects/2026-12-22-hospitality-revpar-channel-rfm-sql/) | `SQL` | `SQL` · `Python` | Modelo relacional hotelero simulado (`720` reservas): segmentación RFM con `NTILE(4)`, ventana `LAG()` y aislamiento Pareto de fuga simulada por comisiones y cancelaciones OTA. |
| **11** | `2026-12-24` | [Industrial Predictive Maintenance & Downtime Risk ML](./projects/2026-12-24-industrial-predictive-maintenance-ml/) | `ML` | `Scikit-Learn` · `Python` | Sobre `850` ciclos IIoT sintéticos (`0.9278 ROC-AUC`), simuló una reducción del `45.20%` en costo total de mantenimiento y paros al optimizar el umbral de `t=0.50` a `t=0.10`. |

---

## Cómo Ejecutar Cualquier Caso en Local

```bash
git clone https://github.com/Blkphxenix/Data-Science-Daily-Lab.git
cd Data-Science-Daily-Lab
pip install -r requirements.txt

# Ejemplo: ejecutar y regenerar métricas/gráficos del caso 02 (ETL)
python projects/2026-12-15-ecommerce-orders-etl-quality/etl_quality_pipeline.py
```

---

## Licencia

Distribuido bajo licencia [MIT](./LICENSE).
