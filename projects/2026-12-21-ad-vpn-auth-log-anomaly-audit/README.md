# Active Directory, VPN & Bastion Auth Log Anomaly Audit

> **Idioma / Language:** **Español** | [English](./README.en.md)

![Track](https://img.shields.io/badge/track-IT%20Operations%20%26%20Systems-E60012?style=flat)
![Stack](https://img.shields.io/badge/PowerShell%205.1%20%7C%20Python-3776AB?style=flat)
![Sample](https://img.shields.io/badge/sample-760%20simulated%20events%20%7C%2014%20principals-181717?style=flat)

> **Datos y Metodología:** Este ejercicio utiliza logs de autenticación generados sintéticamente para simular eventos de Active Directory, VPN y Bastion en un laboratorio controlado de PowerShell y Python. Los hallazgos corresponden al escenario simulado y no a registros SIEM de una organización real.

## Contexto del Problema

En entornos corporativos híbridos que combinan **Active Directory (`AD_Kerberos`)**, túneles **`VPN_SSL`**, **`SSO_SAML`** y saltos **`RDP_Bastion`**, las brechas de identidad se originan principalmente por excepciones de autenticación multifactor heredada (*legacy bypass*), conexiones desde infraestructura anónima o *cloud hosting* y demoras de contención sobre cuentas privilegiadas. Este caso audita **760 eventos de telemetría SIEM** sobre **14 identidades corporativas** (`Standard_User`, `Service_Account` y `Privileged_Admin`) durante 14 días para cuantificar la superficie real de compromiso, el escalamiento de privilegios y el cumplimiento de SLA de contención SOC.

---

## Resultados Cuantitativos (Escenario Simulado)

### 1. Resumen Global e Impacto de Exposición MFA (`mfa_status`)

La auditoría registró **95 compromisos confirmados** (**`12.50%`**), **254 amenazas severas** (`Confirmed_Compromise` + `Suspicious_Blocked`, **`33.42%`**) y **161 intentos de escalamiento de privilegios** (**`21.18%`**). El cumplimiento global del SLA de contención SOC fue de **`75.13%`** (**189** incumplimientos), con un tiempo medio de respuesta de **`27.57 min`** (mediana **`18.50 min`**, `P95` **`71.02 min`**).

| Estado MFA | Eventos (`%`) | Amenazas Severas (`%`) | Compromisos Confirmados (`%`) | Escalamiento Privilegios | Breach SLA Contención | Risk Score Medio |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`Verified`** | `453` (`59.61%`) | `53` (`11.70%`) | `7` (**`1.55%`**) | `43` (`9.49%`) | `41` (`9.05%`) | `25.30` |
| **`Push_Denied`** | `111` (`14.61%`) | `100` (**`90.09%`**) | `28` (`25.23%`) | `37` (`33.33%`) | `48` (`43.24%`) | `75.77` |
| **`Bypassed_Legacy`** | `196` (`25.79%`) | `101` (`51.53%`) | `60` (**`30.61%`**) | `81` (**`41.33%`**) | `100` (**`51.02%`**) | `64.45` |

Las sesiones con **`Bypassed_Legacy`** presentan una tasa de compromiso **19.75× mayor** que las sesiones **`Verified`** (`30.61%` frente a `1.55%`). En conjunto, `Bypassed_Legacy` (`60`) y `Push_Denied` (`28`) explican el **`92.63%`** (**`88/95`**) de todos los compromisos confirmados.

### 2. Perfil de Amenaza por Origen ASN y Canal de Acceso

| Origen ASN | Eventos | Amenazas Severas (`%`) | Compromisos (`%`) | Breach SLA (`%`) | Respuesta Media (`P95`) | Intentos Fallidos (15m) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`Anonymizer_VPN`** | `72` | `69` (**`95.83%`**) | `38` (**`52.78%`**) | `42` (**`58.33%`**) | `51.63 min` (`88.18`) | `31.54` |
| **`Cloud_Hosting`** | `99` | `90` (**`90.91%`**) | `49` (**`49.49%`**) | `49` (`49.49%`) | `48.43 min` (`86.03`) | `31.26` |
| **`ISP_Residential`** | `249` | `44` (`17.67%`) | `6` (`2.41%`) | `38` (`15.26%`) | `19.11 min` (`57.36`) | `3.52` |
| **`Corporate_LAN`** | `340` | `51` (`15.00%`) | `2` (`0.59%`) | `60` (`17.65%`) | `22.60 min` (`56.56`) | `4.39` |

Los orígenes **`Cloud_Hosting`** y **`Anonymizer_VPN`** representan el **`22.50%`** del tráfico (`171/760` eventos), pero concentran el **`91.58%`** (**`87/95`**) de los compromisos confirmados y el **`62.60%`** (**`159/254`**) de las amenazas severas.

| Canal de Autenticación | Eventos | Amenazas Severas (`%`) | Compromisos (`%`) | Escalamiento Privilegios | Breach SLA (`%`) | Risk Score Medio |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`RDP_Bastion`** | `105` | `68` (**`64.76%`**) | `32` (**`30.48%`**) | `41` (**`39.05%`**) | `46` (**`43.81%`**) | `63.33` |
| **`VPN_SSL`** | `220` | `95` (`43.18%`) | `42` (`19.09%`) | `54` (`24.55%`) | `60` (`27.27%`) | `51.85` |
| **`SSO_SAML`** | `191` | `39` (`20.42%`) | `13` (`6.81%`) | `32` (`16.75%`) | `37` (`19.37%`) | `33.93` |
| **`AD_Kerberos`** | `244` | `52` (`21.31%`) | `8` (`3.28%`) | `34` (`13.93%`) | `46` (`18.85%`) | `32.64` |

### 3. Cumplimiento de SLA por Nivel de Cuenta e Indicadores de Intrusión

| Nivel de Cuenta | Objetivo SLA | Eventos | Breach SLA (`%`) | Compromisos (`%`) | Escalamiento Privilegios | Respuesta Media (`P95`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`Privileged_Admin`** | `15 min` | `161` | `88` (**`54.66%`**) | `24` (`14.91%`) | `56` (**`34.78%`**) | `27.19 min` (`74.60`) |
| **`Service_Account`** | `30 min` | `114` | `54` (**`47.37%`**) | `15` (`13.16%`) | `28` (`24.56%`) | `32.41 min` (`73.94`) |
| **`Standard_User`** | `60 min` | `485` | `47` (`9.69%`) | `56` (`11.55%`) | `77` (`15.88%`) | `26.56 min` (`69.86`) |

- **Concentración de brechas SLA en identidades críticas:** `Privileged_Admin` (`88`) y `Service_Account` (`54`) acumulan el **`75.13%`** (**`142/189`**) de los incumplimientos de SLA de contención. Las cuentas `adm-sec01@corp.local` (`12` compromisos, `54` brechas SLA) y `adm-net02@corp.local` (`12` compromisos, `34` brechas SLA) lideran la exposición operativa, seguidas por `svc-erp-sync@corp.local` (`11` compromisos, `52.23` de *risk score* medio).
- **Viaje imposible (`geo_velocity_kmh > 850`):** **167 eventos** (`21.97%` del total), con **`100.00%`** clasificados como amenaza severa y **`53.29%`** como compromiso confirmado.
- **Ráfagas de fuerza bruta (`failed_attempts_15m >= 15`):** **178 eventos** (`23.42%` del total) que suman **5,886 intentos fallidos**, activando bloqueo automático de cuenta en Active Directory en el **`94.94%`** de los casos (**176** bloqueos totales en la flota).

---

## Visualizaciones Diagnósticas

![Impacto del Estado MFA y Perfil de Amenaza por Origen ASN](./plots/01_mfa_and_asn_threat_exposure.png)

![Incumplimiento de SLA de Contención y Escalamiento por Canal](./plots/02_tier_sla_and_escalation_drivers.png)

---

## Recomendaciones Operativas

1. **Bloqueo de Acceso Condicional por ASN y eliminación de `Bypassed_Legacy`:** Bloquear autenticaciones interactivas desde rangos `Anonymizer_VPN` y `Cloud_Hosting` no autorizados en la VPN/SSO y migrar las cuentas `Service_Account` y sesiones `RDP_Bastion` hacia certificados FIDO2/PAM con rotación automática. Esto mitiga directamente el vector responsable del **`92.63%`** de los compromisos confirmados.
2. **Contención SOAR automatizada (`< 5 min`) para `Privileged_Admin` y `RDP_Bastion`:** Desplegar *playbooks* de revocación inmediata de tickets Kerberos/sesiones VPN ante alertas de `geo_velocity_kmh > 850` o `Push_Denied` repetido, reduciendo el incumplimiento de SLA en cuentas privilegiadas desde **`54.66%`** (`P95` de `74.60 min`) por debajo del umbral objetivo de `15 min`.

---

## Ejecución

- **Dataset de telemetría:** `./data/ad_vpn_auth_logs_2026.csv` (`760` registros × `20` variables)
- **Auditoría SysAdmin (PowerShell):** `./audit_auth_logs.ps1` (exporta `./output/ad_auth_audit_summary.json` y `./output/high_risk_accounts.csv`)
- **Módulo analítico (Python):** `./auth_anomaly_diagnostics.py` (exporta `./output/auth_diagnostics_py.json` y figuras `./plots/*.png`)

```powershell
powershell -ExecutionPolicy Bypass -File .\audit_auth_logs.ps1
```

```bash
python auth_anomaly_diagnostics.py
```

**Salida Verificada del Script:**

```text
Events: 760 | Compromises: 95 (12.5%) | Severe Threats: 254 (33.42%) | SLA Compliance: 75.13%
```
