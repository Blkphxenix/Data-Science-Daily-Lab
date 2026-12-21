"""Active Directory, VPN & Privileged Auth Log Anomaly Diagnostics."""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import mean, median
from typing import Any, Dict, List, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


SLA_TARGET_BY_TIER: Dict[str, int] = {
    "Privileged_Admin": 15,
    "Service_Account": 30,
    "Standard_User": 60,
}

ACCOUNTS: List[Tuple[str, str, str]] = [
    ("adm-sec01@corp.local", "Privileged_Admin", "IT_Ops"),
    ("adm-net02@corp.local", "Privileged_Admin", "IT_Ops"),
    ("svc-backup@corp.local", "Service_Account", "IT_Ops"),
    ("svc-erp-sync@corp.local", "Service_Account", "Finance"),
    ("j.martinez@corp.local", "Standard_User", "Engineering"),
    ("a.rodriguez@corp.local", "Standard_User", "Engineering"),
    ("m.sanchez@corp.local", "Standard_User", "Finance"),
    ("c.ramirez@corp.local", "Standard_User", "Finance"),
    ("l.torres@corp.local", "Standard_User", "Sales"),
    ("d.flores@corp.local", "Standard_User", "Sales"),
    ("p.morales@corp.local", "Standard_User", "Support"),
    ("r.castillo@corp.local", "Standard_User", "Support"),
    ("v.herrera@corp.local", "Standard_User", "Engineering"),
    ("n.vargas@corp.local", "Standard_User", "IT_Ops"),
]


@dataclass(frozen=True)
class AuthEvent:
    """Typed SIEM authentication telemetry record."""

    event_id: str
    timestamp_utc: str
    user_principal: str
    account_tier: str
    department: str
    auth_channel: str
    source_ip: str
    source_country: str
    asn_category: str
    mfa_status: str
    failed_attempts_15m: int
    geo_velocity_kmh: float
    off_hours_flag: bool
    ad_account_locked: bool
    privilege_escalation_attempt: bool
    session_risk_score: float
    soc_disposition: str
    response_minutes: float
    sla_target_minutes: int
    containment_sla_breached: bool


def percentile(values: List[float], pct: float) -> float:
    """Compute linear-interpolated percentile on a non-empty float list."""
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = (pct / 100.0) * (len(ordered) - 1)
    lo = math.floor(idx)
    hi = math.ceil(idx)
    if lo == hi:
        return round(ordered[lo], 2)
    frac = idx - lo
    return round(ordered[lo] + frac * (ordered[hi] - ordered[lo]), 2)


def generate_dataset(csv_path: Path, n_rows: int = 760, seed: int = 20261221) -> None:
    """Generate deterministic corporate AD/VPN authentication audit logs."""
    rng = random.Random(seed)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    start_dt = datetime(2026, 12, 7, 0, 0, tzinfo=timezone.utc)

    asn_weights = [
        ("Corporate_LAN", 0.44),
        ("ISP_Residential", 0.34),
        ("Cloud_Hosting", 0.13),
        ("Anonymizer_VPN", 0.09),
    ]
    asn_names = [a[0] for a in asn_weights]
    asn_probs = [a[1] for a in asn_weights]

    fieldnames = [
        "event_id",
        "timestamp_utc",
        "user_principal",
        "account_tier",
        "department",
        "auth_channel",
        "source_ip",
        "source_country",
        "asn_category",
        "mfa_status",
        "failed_attempts_15m",
        "geo_velocity_kmh",
        "off_hours_flag",
        "ad_account_locked",
        "privilege_escalation_attempt",
        "session_risk_score",
        "soc_disposition",
        "response_minutes",
        "sla_target_minutes",
        "containment_sla_breached",
    ]

    tier_weights = [
        1.6 if acc[1] == "Privileged_Admin" else 1.1 if acc[1] == "Service_Account" else 1.0
        for acc in ACCOUNTS
    ]

    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()

        for i in range(1, n_rows + 1):
            event_dt = start_dt + timedelta(minutes=rng.randint(0, 14 * 24 * 60 - 1))
            user_principal, account_tier, department = rng.choices(ACCOUNTS, weights=tier_weights, k=1)[0]
            asn_category = rng.choices(asn_names, weights=asn_probs, k=1)[0]

            if asn_category == "Corporate_LAN":
                auth_channel = rng.choices(["AD_Kerberos", "SSO_SAML", "RDP_Bastion"], weights=[0.62, 0.25, 0.13], k=1)[0]
                source_ip = f"10.20.{rng.randint(1, 14)}.{rng.randint(10, 240)}"
                source_country = rng.choices(["MX", "US"], weights=[0.78, 0.22], k=1)[0]
            elif asn_category == "ISP_Residential":
                auth_channel = rng.choices(["VPN_SSL", "SSO_SAML", "AD_Kerberos"], weights=[0.56, 0.36, 0.08], k=1)[0]
                source_ip = f"189.{rng.randint(130, 220)}.{rng.randint(1, 250)}.{rng.randint(2, 250)}"
                source_country = rng.choices(["MX", "US", "BR"], weights=[0.68, 0.24, 0.08], k=1)[0]
            elif asn_category == "Cloud_Hosting":
                auth_channel = rng.choices(["VPN_SSL", "RDP_Bastion", "SSO_SAML", "AD_Kerberos"], weights=[0.42, 0.30, 0.18, 0.10], k=1)[0]
                source_ip = f"45.{rng.randint(32, 198)}.{rng.randint(1, 250)}.{rng.randint(2, 250)}"
                source_country = rng.choices(["US", "DE", "NL", "RU", "CN"], weights=[0.28, 0.22, 0.18, 0.18, 0.14], k=1)[0]
            else:
                auth_channel = rng.choices(["VPN_SSL", "RDP_Bastion", "SSO_SAML"], weights=[0.48, 0.37, 0.15], k=1)[0]
                source_ip = f"185.{rng.randint(100, 240)}.{rng.randint(1, 250)}.{rng.randint(2, 250)}"
                source_country = rng.choices(["NL", "RU", "CN", "DE", "BR"], weights=[0.28, 0.26, 0.20, 0.14, 0.12], k=1)[0]

            if account_tier == "Service_Account":
                mfa_status = rng.choices(["Bypassed_Legacy", "Verified"], weights=[0.64, 0.36], k=1)[0]
            elif auth_channel in ("AD_Kerberos", "RDP_Bastion"):
                mfa_status = rng.choices(["Verified", "Bypassed_Legacy", "Push_Denied"], weights=[0.52, 0.32, 0.16], k=1)[0]
            elif asn_category in ("Cloud_Hosting", "Anonymizer_VPN"):
                mfa_status = rng.choices(["Verified", "Push_Denied", "Bypassed_Legacy"], weights=[0.28, 0.44, 0.28], k=1)[0]
            else:
                mfa_status = rng.choices(["Verified", "Push_Denied", "Bypassed_Legacy"], weights=[0.84, 0.10, 0.06], k=1)[0]

            local_hour = (event_dt.hour - 6) % 24
            off_hours_flag = local_hour < 7 or local_hour >= 20 or event_dt.weekday() >= 5

            is_hostile_asn = asn_category in ("Cloud_Hosting", "Anonymizer_VPN")
            if is_hostile_asn and mfa_status != "Verified":
                failed_attempts_15m = rng.randint(14, 68)
                geo_velocity_kmh = round(rng.uniform(720.0, 4800.0), 1)
            elif is_hostile_asn or mfa_status == "Push_Denied":
                failed_attempts_15m = rng.randint(5, 28)
                geo_velocity_kmh = round(rng.uniform(120.0, 1650.0), 1)
            elif mfa_status == "Bypassed_Legacy":
                failed_attempts_15m = rng.randint(1, 14)
                geo_velocity_kmh = round(rng.uniform(5.0, 420.0), 1)
            else:
                failed_attempts_15m = rng.choices([0, 1, 2, 3, 4], weights=[0.58, 0.22, 0.11, 0.06, 0.03], k=1)[0]
                geo_velocity_kmh = round(rng.uniform(0.0, 82.0), 1)

            ad_account_locked = failed_attempts_15m >= 18 or (failed_attempts_15m >= 12 and mfa_status == "Push_Denied")

            esc_prob = 0.015
            if mfa_status == "Bypassed_Legacy":
                esc_prob += 0.24
            elif mfa_status == "Push_Denied":
                esc_prob += 0.11
            if is_hostile_asn:
                esc_prob += 0.22
            if account_tier == "Privileged_Admin":
                esc_prob += 0.14
            if auth_channel == "RDP_Bastion":
                esc_prob += 0.10
            privilege_escalation_attempt = rng.random() < min(0.85, esc_prob)

            risk = 8.0
            risk += {"Corporate_LAN": 2.0, "ISP_Residential": 12.0, "Cloud_Hosting": 28.0, "Anonymizer_VPN": 35.0}[asn_category]
            risk += {"Verified": 0.0, "Push_Denied": 22.0, "Bypassed_Legacy": 26.0}[mfa_status]
            risk += min(22.0, failed_attempts_15m * 0.45)
            if geo_velocity_kmh > 850.0:
                risk += 16.0
            if privilege_escalation_attempt:
                risk += 15.0
            if off_hours_flag:
                risk += 5.0
            risk += rng.uniform(-3.5, 3.5)
            session_risk_score = round(max(1.0, min(100.0, risk)), 1)

            if session_risk_score >= 76.0 and (mfa_status == "Bypassed_Legacy" or privilege_escalation_attempt):
                soc_disposition = "Confirmed_Compromise"
            elif session_risk_score >= 54.0 or failed_attempts_15m >= 15 or geo_velocity_kmh > 850.0:
                soc_disposition = "Suspicious_Blocked"
            elif mfa_status == "Bypassed_Legacy" or (off_hours_flag and auth_channel == "RDP_Bastion"):
                soc_disposition = "Policy_Violation"
            else:
                soc_disposition = "Benign"

            sla_target = SLA_TARGET_BY_TIER[account_tier]
            base_resp = {
                "Benign": rng.uniform(3.5, 16.0),
                "Policy_Violation": rng.uniform(11.0, 42.0),
                "Suspicious_Blocked": rng.uniform(14.0, 58.0),
                "Confirmed_Compromise": rng.uniform(22.0, 79.0),
            }[soc_disposition]
            if off_hours_flag:
                base_resp *= 1.32
            if auth_channel == "RDP_Bastion" and mfa_status != "Verified":
                base_resp *= 1.15
            response_minutes = round(base_resp, 1)
            containment_sla_breached = response_minutes > sla_target

            writer.writerow(
                {
                    "event_id": f"AUTH-{i:04d}",
                    "timestamp_utc": event_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "user_principal": user_principal,
                    "account_tier": account_tier,
                    "department": department,
                    "auth_channel": auth_channel,
                    "source_ip": source_ip,
                    "source_country": source_country,
                    "asn_category": asn_category,
                    "mfa_status": mfa_status,
                    "failed_attempts_15m": failed_attempts_15m,
                    "geo_velocity_kmh": geo_velocity_kmh,
                    "off_hours_flag": str(off_hours_flag),
                    "ad_account_locked": str(ad_account_locked),
                    "privilege_escalation_attempt": str(privilege_escalation_attempt),
                    "session_risk_score": session_risk_score,
                    "soc_disposition": soc_disposition,
                    "response_minutes": response_minutes,
                    "sla_target_minutes": sla_target,
                    "containment_sla_breached": str(containment_sla_breached),
                }
            )


def load_events(csv_path: Path) -> List[AuthEvent]:
    """Load CSV authentication telemetry into typed AuthEvent objects."""
    events: List[AuthEvent] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            events.append(
                AuthEvent(
                    event_id=row["event_id"],
                    timestamp_utc=row["timestamp_utc"],
                    user_principal=row["user_principal"],
                    account_tier=row["account_tier"],
                    department=row["department"],
                    auth_channel=row["auth_channel"],
                    source_ip=row["source_ip"],
                    source_country=row["source_country"],
                    asn_category=row["asn_category"],
                    mfa_status=row["mfa_status"],
                    failed_attempts_15m=int(row["failed_attempts_15m"]),
                    geo_velocity_kmh=float(row["geo_velocity_kmh"]),
                    off_hours_flag=row["off_hours_flag"].strip().lower() == "true",
                    ad_account_locked=row["ad_account_locked"].strip().lower() == "true",
                    privilege_escalation_attempt=row["privilege_escalation_attempt"].strip().lower() == "true",
                    session_risk_score=float(row["session_risk_score"]),
                    soc_disposition=row["soc_disposition"],
                    response_minutes=float(row["response_minutes"]),
                    sla_target_minutes=int(row["sla_target_minutes"]),
                    containment_sla_breached=row["containment_sla_breached"].strip().lower() == "true",
                )
            )
    return events


def summarize_slice(events: List[AuthEvent]) -> Dict[str, Any]:
    """Compute security exposure, threat incidence, and SLA metrics for an event slice."""
    count = len(events)
    if count == 0:
        return {
            "events": 0,
            "compromises": 0,
            "compromise_pct": 0.0,
            "severe_threats": 0,
            "severe_threat_pct": 0.0,
            "priv_esc_count": 0,
            "priv_esc_pct": 0.0,
            "sla_breaches": 0,
            "sla_breach_pct": 0.0,
            "mean_risk_score": 0.0,
            "mean_response_min": 0.0,
            "p95_response_min": 0.0,
            "mean_failed_attempts": 0.0,
        }

    compromises = sum(1 for e in events if e.soc_disposition == "Confirmed_Compromise")
    severe = sum(1 for e in events if e.soc_disposition in {"Confirmed_Compromise", "Suspicious_Blocked"})
    priv_esc = sum(1 for e in events if e.privilege_escalation_attempt)
    breaches = sum(1 for e in events if e.containment_sla_breached)
    responses = [e.response_minutes for e in events]

    return {
        "events": count,
        "compromises": compromises,
        "compromise_pct": round((compromises / count) * 100.0, 2),
        "severe_threats": severe,
        "severe_threat_pct": round((severe / count) * 100.0, 2),
        "priv_esc_count": priv_esc,
        "priv_esc_pct": round((priv_esc / count) * 100.0, 2),
        "sla_breaches": breaches,
        "sla_breach_pct": round((breaches / count) * 100.0, 2),
        "mean_risk_score": round(mean(e.session_risk_score for e in events), 2),
        "mean_response_min": round(mean(responses), 2),
        "p95_response_min": percentile(responses, 95.0),
        "mean_failed_attempts": round(mean(e.failed_attempts_15m for e in events), 2),
    }


def run_diagnostics(csv_path: Path, output_dir: Path) -> Dict[str, Any]:
    """Run security audit diagnostics and write structured JSON report."""
    events = load_events(csv_path)
    total = len(events)

    by_mfa: Dict[str, List[AuthEvent]] = defaultdict(list)
    by_asn: Dict[str, List[AuthEvent]] = defaultdict(list)
    by_tier: Dict[str, List[AuthEvent]] = defaultdict(list)
    by_channel: Dict[str, List[AuthEvent]] = defaultdict(list)
    by_disp: Dict[str, List[AuthEvent]] = defaultdict(list)
    by_user: Dict[str, List[AuthEvent]] = defaultdict(list)

    for ev in events:
        by_mfa[ev.mfa_status].append(ev)
        by_asn[ev.asn_category].append(ev)
        by_tier[ev.account_tier].append(ev)
        by_channel[ev.auth_channel].append(ev)
        by_disp[ev.soc_disposition].append(ev)
        by_user[ev.user_principal].append(ev)

    impossible_travel = [e for e in events if e.geo_velocity_kmh > 850.0]
    brute_force = [e for e in events if e.failed_attempts_15m >= 15]
    locked_events = [e for e in events if e.ad_account_locked]

    user_ranking = []
    for user, grp in by_user.items():
        stats = summarize_slice(grp)
        user_ranking.append(
            {
                "user_principal": user,
                "account_tier": grp[0].account_tier,
                "department": grp[0].department,
                **stats,
            }
        )
    user_ranking.sort(key=lambda r: (r["compromises"], r["severe_threats"], r["mean_risk_score"]), reverse=True)

    overall = summarize_slice(events)
    report: Dict[str, Any] = {
        "total_events": total,
        "unique_principals": len(by_user),
        "overall": {
            **overall,
            "median_response_min": round(median(e.response_minutes for e in events), 2),
            "sla_compliance_pct": round(100.0 - overall["sla_breach_pct"], 2),
        },
        "disposition_breakdown": {
            k: summarize_slice(by_disp[k])
            for k in ("Benign", "Policy_Violation", "Suspicious_Blocked", "Confirmed_Compromise")
        },
        "mfa_exposure": {
            k: summarize_slice(by_mfa[k])
            for k in ("Verified", "Push_Denied", "Bypassed_Legacy")
        },
        "asn_threat_profile": {
            k: summarize_slice(by_asn[k])
            for k in ("Corporate_LAN", "ISP_Residential", "Cloud_Hosting", "Anonymizer_VPN")
        },
        "tier_containment_sla": {
            k: {
                "sla_target_minutes": SLA_TARGET_BY_TIER[k],
                **summarize_slice(by_tier[k]),
            }
            for k in ("Privileged_Admin", "Service_Account", "Standard_User")
        },
        "channel_breakdown": {
            k: summarize_slice(by_channel[k])
            for k in ("AD_Kerberos", "VPN_SSL", "SSO_SAML", "RDP_Bastion")
        },
        "anomaly_signatures": {
            "impossible_travel_gt_850kmh": {
                "count": len(impossible_travel),
                "share_pct": round((len(impossible_travel) / total) * 100.0, 2),
                "severe_threat_pct": summarize_slice(impossible_travel)["severe_threat_pct"],
                "compromise_pct": summarize_slice(impossible_travel)["compromise_pct"],
            },
            "brute_force_burst_ge_15": {
                "count": len(brute_force),
                "share_pct": round((len(brute_force) / total) * 100.0, 2),
                "total_failed_attempts": sum(e.failed_attempts_15m for e in brute_force),
                "lockout_rate_pct": round(
                    (sum(1 for e in brute_force if e.ad_account_locked) / len(brute_force)) * 100.0, 2
                )
                if brute_force
                else 0.0,
            },
            "ad_lockouts_total": len(locked_events),
        },
        "top_risk_principals": user_ranking[:5],
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    out_file = output_dir / "auth_diagnostics_py.json"
    out_file.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def _style_axis(ax: Any, title: str, ylabel: str, ymax: float) -> None:
    """Apply uniform clean styling to a Matplotlib axis."""
    ax.set_title(title, fontsize=11, fontweight="bold", color="#0F172A", pad=10)
    ax.set_ylabel(ylabel, fontsize=9.5, color="#334155")
    ax.set_ylim(0, ymax)
    ax.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(colors="#334155", labelsize=9)


def generate_plots(report: Dict[str, Any], plots_dir: Path) -> None:
    """Export two 200-DPI 2-panel diagnostic figures into ./plots/."""
    plots_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.sans-serif": "DejaVu Sans", "axes.edgecolor": "#CBD5E1"})

    # Figure 1: MFA Exposure & ASN Threat Profile
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.5), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")

    mfa_order = ["Verified", "Push_Denied", "Bypassed_Legacy"]
    mfa_data = report["mfa_exposure"]
    mfa_comp = [mfa_data[k]["compromise_pct"] for k in mfa_order]
    mfa_sev = [mfa_data[k]["severe_threat_pct"] for k in mfa_order]
    x1 = list(range(len(mfa_order)))
    w = 0.36
    b1 = ax1.bar([x - w / 2 for x in x1], mfa_sev, width=w, color="#334155", label="Amenaza Severa (%)")
    b2 = ax1.bar([x + w / 2 for x in x1], mfa_comp, width=w, color="#DC2626", label="Compromiso Confirmado (%)")
    ax1.set_xticks(x1)
    ax1.set_xticklabels(mfa_order)
    _style_axis(ax1, "Impacto del Estado MFA en Compromisos y Amenazas", "Tasa de Eventos (%)", max(mfa_sev) * 1.24)
    ax1.legend(frameon=False, fontsize=8.5, loc="upper left")
    for bar in list(b1) + list(b2):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.4,
            f"{bar.get_height():.1f}%",
            ha="center",
            fontsize=8.2,
            fontweight="bold",
            color="#0F172A",
        )

    asn_order = ["Corporate_LAN", "ISP_Residential", "Cloud_Hosting", "Anonymizer_VPN"]
    asn_data = report["asn_threat_profile"]
    asn_sev = [asn_data[k]["severe_threat_pct"] for k in asn_order]
    asn_cnt = [asn_data[k]["severe_threats"] for k in asn_order]
    asn_colors = ["#0F172A", "#334155", "#DC2626", "#DC2626"]
    b_asn = ax2.bar(asn_order, asn_sev, width=0.52, color=asn_colors)
    ax2.set_xticks(list(range(len(asn_order))))
    ax2.set_xticklabels(["Corporate\nLAN", "ISP\nResidential", "Cloud\nHosting", "Anonymizer\nVPN"])
    _style_axis(ax2, "Tasa de Amenaza Severa por Origen ASN", "Amenaza Severa (%)", max(asn_sev) * 1.24)
    for bar, rate, cnt in zip(b_asn, asn_sev, asn_cnt):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.8,
            f"{rate:.1f}%\n({cnt} ev.)",
            ha="center",
            fontsize=8.2,
            fontweight="bold",
            color="#0F172A",
        )

    fig.tight_layout()
    fig.savefig(plots_dir / "01_mfa_and_asn_threat_exposure.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    # Figure 2: Account Tier Containment SLA Breach & Auth Channel Risk / Escalation
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.5), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")

    tier_order = ["Privileged_Admin", "Service_Account", "Standard_User"]
    tier_data = report["tier_containment_sla"]
    tier_breach = [tier_data[k]["sla_breach_pct"] for k in tier_order]
    tier_p95 = [tier_data[k]["p95_response_min"] for k in tier_order]
    tier_colors = ["#DC2626", "#334155", "#0F172A"]
    b_t = ax1.bar(tier_order, tier_breach, width=0.50, color=tier_colors)
    ax1.set_xticks(list(range(len(tier_order))))
    ax1.set_xticklabels(["Privileged\nAdmin (15m)", "Service\nAccount (30m)", "Standard\nUser (60m)"])
    _style_axis(ax1, "Incumplimiento de SLA de Contención por Nivel", "Breach SLA (%)", max(tier_breach) * 1.28)
    for bar, br, p95 in zip(b_t, tier_breach, tier_p95):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.5,
            f"{br:.1f}%\n(P95: {p95:.1f}m)",
            ha="center",
            fontsize=8.2,
            fontweight="bold",
            color="#0F172A",
        )

    ch_data = report["channel_breakdown"]
    ch_order = sorted(ch_data.keys(), key=lambda k: ch_data[k]["priv_esc_pct"], reverse=True)
    ch_esc = [ch_data[k]["priv_esc_pct"] for k in ch_order]
    ch_comp = [ch_data[k]["compromise_pct"] for k in ch_order]
    x2 = list(range(len(ch_order)))
    b_e = ax2.bar([x - w / 2 for x in x2], ch_esc, width=w, color="#0F172A", label="Escalamiento Privilegios (%)")
    b_c = ax2.bar([x + w / 2 for x in x2], ch_comp, width=w, color="#DC2626", label="Compromiso Confirmado (%)")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(ch_order)
    _style_axis(ax2, "Escalamiento de Privilegios y Compromiso por Canal", "Incidencia (%)", max(ch_esc) * 1.28)
    ax2.legend(frameon=False, fontsize=8.5, loc="upper right")
    for bar in list(b_e) + list(b_c):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.7,
            f"{bar.get_height():.1f}%",
            ha="center",
            fontsize=8.0,
            fontweight="bold",
            color="#0F172A",
        )

    fig.tight_layout()
    fig.savefig(plots_dir / "02_tier_sla_and_escalation_drivers.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="AD/VPN Authentication Anomaly & Containment SLA Diagnostics")
    parser.add_argument("--regenerate", action="store_true", help="Regenerate the deterministic CSV dataset before running.")
    args = parser.parse_args()

    base_dir = Path(__file__).resolve().parent
    csv_path = base_dir / "data" / "ad_vpn_auth_logs_2026.csv"
    if args.regenerate or not csv_path.exists():
        generate_dataset(csv_path)

    report = run_diagnostics(csv_path=csv_path, output_dir=base_dir / "output")
    generate_plots(report=report, plots_dir=base_dir / "plots")

    ov = report["overall"]
    print(
        f"Events: {report['total_events']} | "
        f"Compromises: {ov['compromises']} ({ov['compromise_pct']}%) | "
        f"Severe Threats: {ov['severe_threats']} ({ov['severe_threat_pct']}%) | "
        f"SLA Compliance: {ov['sla_compliance_pct']}%"
    )


if __name__ == "__main__":
    main()
