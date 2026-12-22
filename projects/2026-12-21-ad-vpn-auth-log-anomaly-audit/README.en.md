# Active Directory, VPN & Bastion Auth Log Anomaly Audit

> **Language:** [Español](./README.md) | **English**

![Track](https://img.shields.io/badge/track-IT%20Operations%20%26%20Systems-E60012?style=flat)
![Stack](https://img.shields.io/badge/PowerShell%205.1%20%7C%20Python-3776AB?style=flat)
![Sample](https://img.shields.io/badge/sample-760%20simulated%20events%20%7C%2014%20principals-181717?style=flat)

> **Data & Methodology:** This case study uses synthetically generated authentication logs designed to simulate Active Directory, VPN, and Bastion telemetry for practicing PowerShell and Python security log auditing. Findings reflect the simulated dataset and are not actual corporate SIEM records.

## Problem Context

In hybrid enterprise environments combining **Active Directory (`AD_Kerberos`)**, **`VPN_SSL`** tunnels, **`SSO_SAML`**, and **`RDP_Bastion`** jump hosts, identity compromises overwhelmingly originate from legacy multifactor authentication bypasses, connections routed through anonymizer or cloud-hosting ASNs, and delayed containment on privileged accounts. This audit analyzes **760 SIEM authentication events** across **14 corporate principals** (`Standard_User`, `Service_Account`, and `Privileged_Admin`) over a 14-day window to quantify compromise exposure, privilege escalation, and SOC containment SLA compliance.

---

## Quantitative Results (Simulated Scenario)

### 1. Overall Security Posture & MFA Exposure Impact (`mfa_status`)

The audit recorded **95 confirmed compromises** (**`12.50%`**), **254 severe threats** (`Confirmed_Compromise` + `Suspicious_Blocked`, **`33.42%`**), and **161 privilege escalation attempts** (**`21.18%`**). Overall SOC containment SLA compliance stood at **`75.13%`** (**189** breaches), with a mean response time of **`27.57 min`** (median **`18.50 min`**, `P95` **`71.02 min`**).

| MFA Posture | Events (`%`) | Severe Threats (`%`) | Confirmed Compromises (`%`) | Privilege Escalations | Containment SLA Breaches | Mean Risk Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`Verified`** | `453` (`59.61%`) | `53` (`11.70%`) | `7` (**`1.55%`**) | `43` (`9.49%`) | `41` (`9.05%`) | `25.30` |
| **`Push_Denied`** | `111` (`14.61%`) | `100` (**`90.09%`**) | `28` (`25.23%`) | `37` (`33.33%`) | `48` (`43.24%`) | `75.77` |
| **`Bypassed_Legacy`** | `196` (`25.79%`) | `101` (`51.53%`) | `60` (**`30.61%`**) | `81` (**`41.33%`**) | `100` (**`51.02%`**) | `64.45` |

Sessions using **`Bypassed_Legacy`** exhibit a confirmed compromise rate **19.75× higher** than **`Verified`** sessions (`30.61%` vs. `1.55%`). Together, `Bypassed_Legacy` (`60`) and `Push_Denied` (`28`) account for **`92.63%`** (**`88/95`**) of all confirmed compromises.

### 2. Threat Profile by Source ASN & Access Channel

| Source ASN | Events | Severe Threats (`%`) | Compromises (`%`) | SLA Breaches (`%`) | Mean Response (`P95`) | Failed Attempts (15m) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`Anonymizer_VPN`** | `72` | `69` (**`95.83%`**) | `38` (**`52.78%`**) | `42` (**`58.33%`**) | `51.63 min` (`88.18`) | `31.54` |
| **`Cloud_Hosting`** | `99` | `90` (**`90.91%`**) | `49` (**`49.49%`**) | `49` (`49.49%`) | `48.43 min` (`86.03`) | `31.26` |
| **`ISP_Residential`** | `249` | `44` (`17.67%`) | `6` (`2.41%`) | `38` (`15.26%`) | `19.11 min` (`57.36`) | `3.52` |
| **`Corporate_LAN`** | `340` | `51` (`15.00%`) | `2` (`0.59%`) | `60` (`17.65%`) | `22.60 min` (`56.56`) | `4.39` |

**`Cloud_Hosting`** and **`Anonymizer_VPN`** origins represent only **`22.50%`** of traffic (`171/760` events), yet concentrate **`91.58%`** (**`87/95`**) of confirmed compromises and **`62.60%`** (**`159/254`**) of severe threats.

| Auth Channel | Events | Severe Threats (`%`) | Compromises (`%`) | Privilege Escalations | SLA Breaches (`%`) | Mean Risk Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`RDP_Bastion`** | `105` | `68` (**`64.76%`**) | `32` (**`30.48%`**) | `41` (**`39.05%`**) | `46` (**`43.81%`**) | `63.33` |
| **`VPN_SSL`** | `220` | `95` (`43.18%`) | `42` (`19.09%`) | `54` (`24.55%`) | `60` (`27.27%`) | `51.85` |
| **`SSO_SAML`** | `191` | `39` (`20.42%`) | `13` (`6.81%`) | `32` (`16.75%`) | `37` (`19.37%`) | `33.93` |
| **`AD_Kerberos`** | `244` | `52` (`21.31%`) | `8` (`3.28%`) | `34` (`13.93%`) | `46` (`18.85%`) | `32.64` |

### 3. Containment SLA Compliance by Account Tier & Intrusion Signals

| Account Tier | SLA Target | Events | SLA Breaches (`%`) | Compromises (`%`) | Privilege Escalations | Mean Response (`P95`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`Privileged_Admin`** | `15 min` | `161` | `88` (**`54.66%`**) | `24` (`14.91%`) | `56` (**`34.78%`**) | `27.19 min` (`74.60`) |
| **`Service_Account`** | `30 min` | `114` | `54` (**`47.37%`**) | `15` (`13.16%`) | `28` (`24.56%`) | `32.41 min` (`73.94`) |
| **`Standard_User`** | `60 min` | `485` | `47` (`9.69%`) | `56` (`11.55%`) | `77` (`15.88%`) | `26.56 min` (`69.86`) |

- **SLA breach concentration on critical identities:** `Privileged_Admin` (`88`) and `Service_Account` (`54`) account for **`75.13%`** (**`142/189`**) of all containment SLA breaches. `adm-sec01@corp.local` (`12` compromises, `54` SLA breaches) and `adm-net02@corp.local` (`12` compromises, `34` SLA breaches) lead operational exposure, followed by `svc-erp-sync@corp.local` (`11` compromises, `52.23` mean risk score).
- **Impossible travel (`geo_velocity_kmh > 850`):** **167 events** (`21.97%` of total), with **`100.00%`** classified as severe threats and **`53.29%`** resulting in confirmed compromise.
- **Brute-force bursts (`failed_attempts_15m >= 15`):** **178 events** (`23.42%` of total) accumulating **5,886 failed login attempts**, triggering automated Active Directory account lockouts in **`94.94%`** of bursts (**176** total lockouts).

---

## Diagnostic Visualizations

![MFA Posture Impact and Threat Exposure by Source ASN](./plots/01_mfa_and_asn_threat_exposure.png)

![Containment SLA Breaches by Account Tier and Channel Escalation Drivers](./plots/02_tier_sla_and_escalation_drivers.png)

---

## Operational Recommendations

1. **Conditional Access ASN blocking and retirement of `Bypassed_Legacy`:** Block interactive authentication from unauthorized `Anonymizer_VPN` and `Cloud_Hosting` ranges on VPN/SSO endpoints and migrate `Service_Account` and `RDP_Bastion` sessions to FIDO2/PAM short-lived certificates. This directly mitigates the vector behind **`92.63%`** of confirmed compromises.
2. **Automated SOAR containment (`< 5 min`) for `Privileged_Admin` and `RDP_Bastion`:** Deploy automated Kerberos ticket and VPN session revocation playbooks triggered by `geo_velocity_kmh > 850` or repeated `Push_Denied` challenges, cutting privileged SLA breach rates from **`54.66%`** (`P95` `74.60 min`) well below the `15 min` target.

---

## Execution

- **Telemetry dataset:** `./data/ad_vpn_auth_logs_2026.csv` (`760` rows × `20` variables)
- **SysAdmin audit (PowerShell):** `./audit_auth_logs.ps1` (exports `./output/ad_auth_audit_summary.json` and `./output/high_risk_accounts.csv`)
- **Analytical module (Python):** `./auth_anomaly_diagnostics.py` (exports `./output/auth_diagnostics_py.json` and `./plots/*.png`)

```powershell
powershell -ExecutionPolicy Bypass -File .\audit_auth_logs.ps1
```

```bash
python auth_anomaly_diagnostics.py
```

**Verified Script Console Output:**

```text
Events: 760 | Compromises: 95 (12.5%) | Severe Threats: 254 (33.42%) | SLA Compliance: 75.13%
```
