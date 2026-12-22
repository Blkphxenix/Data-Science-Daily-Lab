# Hybrid Server Fleet Telemetry & ITSM SLA Diagnostics

> **Idioma / Language:** **Español** | [English](./README.en.md)

![Track](https://img.shields.io/badge/track-IT%20Operations%20%26%20Systems-E60012?style=flat)
![Stack](https://img.shields.io/badge/PowerShell%205.1%20%7C%20Python-3776AB?style=flat)
![Sample](https://img.shields.io/badge/sample-650%20simulated%20incidents%20%7C%2016%20hosts-181717?style=flat)

> **Datos y Metodología:** Este ejercicio utiliza telemetría de servidores e incidentes ITSM generada sintéticamente para simular un entorno híbrido de práctica en PowerShell y Python. Los indicadores corresponden al escenario simulado y no a infraestructura corporativa real.

## Contexto del Problema

En infraestructuras híbridas distribuidas entre nube pública (`us-east-1`, `eu-west-1`) y centros de datos locales (`onprem-dc1`, `onprem-dc2`), el incumplimiento de *SLAs* ITSM rara vez responde a un solo fallo aislado: suele ser el resultado combinado de deuda de parches de seguridad, degradación de enlaces de red e intentos de intrusión sobre servicios expuestos. Este diagnóstico audita **650 eventos de telemetría e incidentes operativos** sobre **16 servidores** (`Production` y `Staging`) durante una ventana de 30 días para cuantificar los disparadores reales de indisponibilidad y *MTTR*.

---

## Resultados Cuantitativos (Escenario Simulado)

### 1. Cumplimiento Global e Impacto del Estado de Parches (`patch_status`)

La flota registró un cumplimiento global de SLA de **71.85%** (**183** incumplimientos de 650 incidentes), con un *MTTR* promedio de **377.12 min** (mediana **241.05 min**) y **219.10 horas** totales de indisponibilidad (`13,146.1` min).

| Estado de Parches | Incidentes (`%`) | Incumplimientos SLA | Tasa Breach SLA | MTTR Promedio | Downtime Total |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`Compliant`** | `361` (`55.54%`) | `16` | **`4.43%`** | `299.75 min` | `85.38 hrs` (`5,122.8 min`) |
| **`Pending_Reboot`** | `140` (`21.54%`) | `50` | **`35.71%`** | `441.01 min` | `54.19 hrs` (`3,251.2 min`) |
| **`Outdated_Critical`** | `149` (`22.92%`) | `117` | **`78.52%`** | `504.53 min` | `79.54 hrs` (`4,772.1 min`) |

Los nodos en estado `Outdated_Critical` presentan una tasa de incumplimiento de SLA **17.72× mayor** que los servidores `Compliant` (`78.52%` frente a `4.43%`) y concentran el **63.93%** (`117` de `183`) de todos los incumplimientos de SLA de la flota.

### 2. Severidad ITSM, MTTR y Salud de Red por Sitio

| Severidad ITSM | Incidentes | Objetivo SLA | MTTR Promedio (`P95`) | Breach SLA (`%`) | Downtime (`hrs`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`P1_Critical`** | `75` | `30 min` | `27.62 min` (`50.30`) | `34` (**`45.33%`**) | `24.34 hrs` |
| **`P2_High`** | `175` | `120 min` | `106.83 min` (`185.69`) | `64` (**`36.57%`**) | `99.06 hrs` |
| **`P3_Medium`** | `264` | `480 min` | `355.09 min` (`663.50`) | `58` (**`21.97%`**) | `95.71 hrs` |
| **`P4_Low`** | `136` | `1440 min` | `960.41 min` (`1868.78`) | `27` (**`19.85%`**) | `0.00 hrs` |

| Sitio / Región | Incidentes | Latencia Media (`P95`) | Packet Loss Medio | Tasa Breach SLA | Downtime (`hrs`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`onprem-dc2`** | `188` | **`92.59 ms`** (`141.42 ms`) | **`2.08%`** | **`52.13%`** | **`78.61 hrs`** |
| **`us-east-1`** | `172` | `27.11 ms` (`80.22 ms`) | `0.37%` | `19.77%` | `57.95 hrs` |
| **`onprem-dc1`** | `164` | `28.53 ms` (`74.44 ms`) | `0.47%` | `18.90%` | `48.80 hrs` |
| **`eu-west-1`** | `126` | `54.06 ms` (`102.32 ms`) | `0.84%` | `15.87%` | `33.74 hrs` |

### 3. Anomalías de Autenticación y Nodos Críticos

- **Ráfagas de fuerza bruta (`failed_auth_attempts >= 25`):** Se detectaron **108 incidentes** (`16.62%` de la flota) que suman **5,904 intentos fallidos** (`54.67` promedio por evento); el **100%** (`108/108`) ocurrió sobre roles perimetrales e identidad (`EdgeGateway` y `DomainController`).
- **Concentración de riesgo en `onprem-dc2`:** Los tres servidores con mayor indisponibilidad —`prd-app-04` (`1,143.7 min`), `core-ad-02` (`1,055.9 min`) y `prd-gw-03` (`1,055.5 min`)— pertenecen a `onprem-dc2` y explican el **24.76%** (`54.25 hrs` de `219.10 hrs`) del *downtime* total.

---

## Visualizaciones Diagnósticas

![Cumplimiento de Parches y Breach de SLA por Severidad](./plots/01_patch_compliance_and_severity_sla.png)

![Latencia de Red y Breach de SLA por Sitio](./plots/02_site_latency_and_sla_breach.png)

---

## Recomendaciones Operativas

1. **Ventanas automáticas de remediación de parches y reinicio controlado:** Eliminar el rezago `Outdated_Critical` y `Pending_Reboot` mediante despliegue escalonado (*rolling reboots* fuera de horario pico). Llevar los nodos rezagados al estado `Compliant` ataca directamente el origen del **91.26%** (`167/183`) de los incumplimientos de SLA.
2. **Auditoría de enlace WAN/switching en `onprem-dc2` y bloqueo adaptativo en `EdgeGateway`/`DomainController`:** Reemplazar o re-enrutar la troncal de `onprem-dc2` (`92.59 ms` y `2.08%` de pérdida de paquetes, **5.62×** peor que `us-east-1`) y aplicar *rate-limiting* / *fail2ban* automático a partir de `>= 15` fallos de autenticación por minuto.

---

## Ejecución

- **Dataset de telemetría:** `./data/server_telemetry_incidents_2026.csv` (`650` registros × `20` variables)
- **Auditoría SysAdmin (PowerShell):** `./audit_infrastructure.ps1` (exporta `./output/infra_audit_summary.json` y `./output/host_risk_ranking.csv`)
- **Módulo analítico (Python):** `./infra_diagnostics.py` (exporta `./output/infra_diagnostics_py.json`)

```powershell
powershell -ExecutionPolicy Bypass -File .\audit_infrastructure.ps1
```

```bash
python infra_diagnostics.py
```

**Salida Verificada del Script:**

```text
Events: 650 | SLA Compliance: 71.85% | Downtime: 219.1 hrs
```
