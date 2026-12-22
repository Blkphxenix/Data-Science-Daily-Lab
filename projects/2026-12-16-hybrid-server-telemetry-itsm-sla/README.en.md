# Hybrid Server Fleet Telemetry & ITSM SLA Diagnostics

> **Language:** [Español](./README.md) | **English**

![Track](https://img.shields.io/badge/track-IT%20Operations%20%26%20Systems-E60012?style=flat)
![Stack](https://img.shields.io/badge/PowerShell%205.1%20%7C%20Python-3776AB?style=flat)
![Sample](https://img.shields.io/badge/sample-650%20simulated%20incidents%20%7C%2016%20hosts-181717?style=flat)

> **Data & Methodology:** This case study uses synthetically generated server telemetry and ITSM incident logs to simulate a hybrid infrastructure environment for practicing PowerShell and Python diagnostics. Metrics reflect the simulated scenario and are not actual enterprise logs.

## Problem Context

Across hybrid server fleets spanning public cloud regions (`us-east-1`, `eu-west-1`) and on-premises data centers (`onprem-dc1`, `onprem-dc2`), ITSM *SLA* breaches rarely stem from isolated hardware faults: they typically reflect compounding security patch debt, WAN link degradation, and brute-force traffic hitting exposed edge services. This diagnostic audits **650 telemetry and incident events** across **16 servers** (`Production` and `Staging`) over a 30-day window to quantify the root drivers of downtime and *MTTR*.

---

## Quantitative Results (Simulated Scenario)

### 1. Fleet SLA Compliance & Patch Posture Impact (`patch_status`)

Overall fleet SLA compliance reached **71.85%** (**183** breaches out of 650 incidents), with a mean *MTTR* of **377.12 min** (median **241.05 min**) and **219.10 total hours** of service downtime (`13,146.1` min).

| Patch Posture | Incidents (`%`) | SLA Breaches | SLA Breach Rate | Mean MTTR | Total Downtime |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`Compliant`** | `361` (`55.54%`) | `16` | **`4.43%`** | `299.75 min` | `85.38 hrs` (`5,122.8 min`) |
| **`Pending_Reboot`** | `140` (`21.54%`) | `50` | **`35.71%`** | `441.01 min` | `54.19 hrs` (`3,251.2 min`) |
| **`Outdated_Critical`** | `149` (`22.92%`) | `117` | **`78.52%`** | `504.53 min` | `79.54 hrs` (`4,772.1 min`) |

Nodes in `Outdated_Critical` state experience an SLA breach rate **17.72× higher** than `Compliant` hosts (`78.52%` vs. `4.43%`) and account for **63.93%** (`117` of `183`) of all fleet SLA breaches.

### 2. ITSM Severity, MTTR & Network Health by Site

| ITSM Severity | Incidents | SLA Target | Mean MTTR (`P95`) | SLA Breaches (`%`) | Downtime (`hrs`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`P1_Critical`** | `75` | `30 min` | `27.62 min` (`50.30`) | `34` (**`45.33%`**) | `24.34 hrs` |
| **`P2_High`** | `175` | `120 min` | `106.83 min` (`185.69`) | `64` (**`36.57%`**) | `99.06 hrs` |
| **`P3_Medium`** | `264` | `480 min` | `355.09 min` (`663.50`) | `58` (**`21.97%`**) | `95.71 hrs` |
| **`P4_Low`** | `136` | `1440 min` | `960.41 min` (`1868.78`) | `27` (**`19.85%`**) | `0.00 hrs` |

| Site / Region | Incidents | Mean Latency (`P95`) | Mean Packet Loss | SLA Breach Rate | Downtime (`hrs`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`onprem-dc2`** | `188` | **`92.59 ms`** (`141.42 ms`) | **`2.08%`** | **`52.13%`** | **`78.61 hrs`** |
| **`us-east-1`** | `172` | `27.11 ms` (`80.22 ms`) | `0.37%` | `19.77%` | `57.95 hrs` |
| **`onprem-dc1`** | `164` | `28.53 ms` (`74.44 ms`) | `0.47%` | `18.90%` | `48.80 hrs` |
| **`eu-west-1`** | `126` | `54.06 ms` (`102.32 ms`) | `0.84%` | `15.87%` | `33.74 hrs` |

### 3. Authentication Anomalies & High-Risk Hosts

- **Brute-force bursts (`failed_auth_attempts >= 25`):** Detected **108 incidents** (`16.62%` of events) totaling **5,904 failed attempts** (`54.67` average per burst); **100%** (`108/108`) targeted perimeter and identity roles (`EdgeGateway` and `DomainController`).
- **Risk concentration in `onprem-dc2`:** The top three hosts by cumulative downtime — `prd-app-04` (`1,143.7 min`), `core-ad-02` (`1,055.9 min`), and `prd-gw-03` (`1,055.5 min`) — all reside in `onprem-dc2` and explain **24.76%** (`54.25 hrs` of `219.10 hrs`) of total fleet downtime.

---

## Diagnostic Visualizations

![Patch Compliance and SLA Breach by Severity](./plots/01_patch_compliance_and_severity_sla.png)

![Network Latency and SLA Breach by Site](./plots/02_site_latency_and_sla_breach.png)

---

## Operational Recommendations

1. **Automated patch remediation windows and controlled rolling reboots:** Clear `Outdated_Critical` and `Pending_Reboot` backlog through off-peak rolling maintenance windows. Bringing lagging hosts into `Compliant` state directly addresses the source of **91.26%** (`167/183`) of SLA breaches.
2. **WAN/switching audit in `onprem-dc2` and adaptive lockout on `EdgeGateway`/`DomainController`:** Reroute or upgrade the `onprem-dc2` uplink (`92.59 ms` latency and `2.08%` packet loss — **5.62×** worse than `us-east-1`) and enforce automated rate-limiting at `>= 15` failed logins per minute.

---

## Execution

- **Telemetry dataset:** `./data/server_telemetry_incidents_2026.csv` (`650` rows × `20` variables)
- **SysAdmin audit (PowerShell):** `./audit_infrastructure.ps1` (exports `./output/infra_audit_summary.json` and `./output/host_risk_ranking.csv`)
- **Analytical module (Python):** `./infra_diagnostics.py` (exports `./output/infra_diagnostics_py.json`)

```powershell
powershell -ExecutionPolicy Bypass -File .\audit_infrastructure.ps1
```

```bash
python infra_diagnostics.py
```

**Verified Script Console Output:**

```text
Events: 650 | SLA Compliance: 71.85% | Downtime: 219.1 hrs
```
