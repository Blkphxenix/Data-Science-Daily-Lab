"""Hybrid Infrastructure Telemetry, Patch Compliance & ITSM SLA Diagnostics."""

from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from statistics import mean, median
from typing import Dict, List
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


@dataclass(frozen=True)
class TelemetryEvent:
    event_id: str
    timestamp: str
    hostname: str
    environment: str
    region_site: str
    server_role: str
    os_family: str
    cpu_pct: float
    mem_pct: float
    disk_io_wait_ms: float
    net_latency_ms: float
    packet_loss_pct: float
    failed_auth_attempts: int
    patch_status: str
    incident_severity: str
    incident_category: str
    mttr_minutes: float
    sla_target_minutes: int
    sla_breached: bool
    downtime_minutes: float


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


def load_events(csv_path: Path) -> List[TelemetryEvent]:
    """Parse raw CSV telemetry and incident records into typed objects."""
    events: List[TelemetryEvent] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            events.append(
                TelemetryEvent(
                    event_id=row["event_id"],
                    timestamp=row["timestamp"],
                    hostname=row["hostname"],
                    environment=row["environment"],
                    region_site=row["region_site"],
                    server_role=row["server_role"],
                    os_family=row["os_family"],
                    cpu_pct=float(row["cpu_pct"]),
                    mem_pct=float(row["mem_pct"]),
                    disk_io_wait_ms=float(row["disk_io_wait_ms"]),
                    net_latency_ms=float(row["net_latency_ms"]),
                    packet_loss_pct=float(row["packet_loss_pct"]),
                    failed_auth_attempts=int(row["failed_auth_attempts"]),
                    patch_status=row["patch_status"],
                    incident_severity=row["incident_severity"],
                    incident_category=row["incident_category"],
                    mttr_minutes=float(row["mttr_minutes"]),
                    sla_target_minutes=int(row["sla_target_minutes"]),
                    sla_breached=(row["sla_breached"].strip().lower() == "true"),
                    downtime_minutes=float(row["downtime_minutes"]),
                )
            )
    return events


def summarize_group(events: List[TelemetryEvent]) -> Dict[str, float]:
    """Compute core SLA, MTTR, and downtime indicators for an event slice."""
    count = len(events)
    breaches = sum(1 for e in events if e.sla_breached)
    downtime_min = sum(e.downtime_minutes for e in events)
    mttrs = [e.mttr_minutes for e in events]
    return {
        "incidents": count,
        "sla_breaches": breaches,
        "sla_breach_pct": round((breaches / count) * 100.0, 2) if count else 0.0,
        "mean_mttr_min": round(mean(mttrs), 2) if mttrs else 0.0,
        "p95_mttr_min": percentile(mttrs, 95.0),
        "total_downtime_min": round(downtime_min, 1),
        "total_downtime_hrs": round(downtime_min / 60.0, 2),
    }


def run_diagnostics(csv_path: Path, output_dir: Path) -> Dict[str, object]:
    """Run full fleet diagnostics and persist JSON report."""
    events = load_events(csv_path)
    total = len(events)
    breached_total = sum(1 for e in events if e.sla_breached)
    total_downtime_min = sum(e.downtime_minutes for e in events)
    mttrs = [e.mttr_minutes for e in events]

    by_patch: Dict[str, List[TelemetryEvent]] = defaultdict(list)
    by_severity: Dict[str, List[TelemetryEvent]] = defaultdict(list)
    by_site: Dict[str, List[TelemetryEvent]] = defaultdict(list)
    for ev in events:
        by_patch[ev.patch_status].append(ev)
        by_severity[ev.incident_severity].append(ev)
        by_site[ev.region_site].append(ev)

    auth_alerts = [e for e in events if e.failed_auth_attempts >= 25]
    auth_edge_ad = [
        e for e in auth_alerts if e.server_role in {"EdgeGateway", "DomainController"}
    ]

    report: Dict[str, object] = {
        "total_events": total,
        "unique_hosts": len({e.hostname for e in events}),
        "sla_compliance_pct": round(((total - breached_total) / total) * 100.0, 2),
        "sla_breached_count": breached_total,
        "overall_mean_mttr_min": round(mean(mttrs), 2),
        "overall_median_mttr_min": round(median(mttrs), 2),
        "total_downtime_hrs": round(total_downtime_min / 60.0, 2),
        "patch_compliance": {
            key: summarize_group(by_patch[key])
            for key in ("Compliant", "Pending_Reboot", "Outdated_Critical")
        },
        "severity_breakdown": {
            key: summarize_group(by_severity[key])
            for key in ("P1_Critical", "P2_High", "P3_Medium", "P4_Low")
        },
        "site_network_health": {
            site: {
                **summarize_group(grp),
                "mean_latency_ms": round(mean(e.net_latency_ms for e in grp), 2),
                "p95_latency_ms": percentile([e.net_latency_ms for e in grp], 95.0),
                "mean_pkt_loss_pct": round(mean(e.packet_loss_pct for e in grp), 2),
            }
            for site, grp in sorted(by_site.items())
        },
        "auth_anomaly_summary": {
            "flagged_incidents": len(auth_alerts),
            "edge_or_ad_share_pct": round((len(auth_edge_ad) / len(auth_alerts)) * 100.0, 2)
            if auth_alerts
            else 0.0,
            "total_failed_attempts": sum(e.failed_auth_attempts for e in auth_alerts),
        },
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    out_file = output_dir / "infra_diagnostics_py.json"
    out_file.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def generate_plots(report: Dict[str, object], plots_dir: Path) -> None:
    """Export 200-DPI patch compliance SLA breach and regional network telemetry charts."""
    plots_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.sans-serif": "DejaVu Sans", "axes.edgecolor": "#CBD5E1"})

    patch_data = report["patch_compliance"]
    sev_data = report["severity_breakdown"]
    site_data = report["site_network_health"]

    # Chart 1: Patch Status SLA Breach & Severity MTTR vs SLA Target
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.4), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")

    p_order = ["Compliant", "Pending_Reboot", "Outdated_Critical"]
    p_rates = [patch_data[k]["sla_breach_pct"] for k in p_order]
    p_counts = [patch_data[k]["sla_breaches"] for k in p_order]
    b1 = ax1.bar(p_order, p_rates, color=["#1E293B", "#EA580C", "#DC2626"], width=0.52)
    ax1.set_title("Incumplimiento de SLA según Estado de Parches", fontsize=11, fontweight="bold", pad=10)
    ax1.set_ylabel("Tasa de Breach SLA (%)")
    ax1.set_ylim(0, 94)
    ax1.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax1.spines[["top", "right"]].set_visible(False)
    for bar, rate, cnt in zip(b1, p_rates, p_counts):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.8,
            f"{rate:.2f}%\n({cnt} breaches)",
            ha="center",
            fontsize=8.5,
            fontweight="bold",
            color="#0F172A",
        )

    s_order = ["P1_Critical", "P2_High", "P3_Medium", "P4_Low"]
    s_rates = [sev_data[k]["sla_breach_pct"] for k in s_order]
    s_hrs = [sev_data[k]["total_downtime_hrs"] for k in s_order]
    b2 = ax2.bar(s_order, s_rates, color=["#DC2626", "#EA580C", "#334155", "#64748B"], width=0.54)
    ax2.set_title("Tasa de Breach SLA y Downtime por Severidad ITSM", fontsize=11, fontweight="bold", pad=10)
    ax2.set_ylabel("Tasa de Breach SLA (%)")
    ax2.set_ylim(0, 56)
    ax2.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax2.spines[["top", "right"]].set_visible(False)
    for bar, rate, hrs in zip(b2, s_rates, s_hrs):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.1,
            f"{rate:.1f}%\n({hrs:.1f} h)",
            ha="center",
            fontsize=8.5,
            fontweight="bold",
            color="#0F172A",
        )

    fig.tight_layout()
    fig.savefig(plots_dir / "01_patch_compliance_and_severity_sla.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    # Chart 2: Site Network Latency (Mean vs P95) & Regional SLA Breach Rate
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.4), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")

    sites = sorted(site_data.keys(), key=lambda k: site_data[k]["sla_breach_pct"], reverse=True)
    mean_lat = [site_data[k]["mean_latency_ms"] for k in sites]
    p95_lat = [site_data[k]["p95_latency_ms"] for k in sites]
    x_pos = list(range(len(sites)))
    w = 0.36
    b_m = ax1.bar([x - w / 2 for x in x_pos], mean_lat, width=w, label="Latencia Media (ms)", color="#1E293B")
    b_p = ax1.bar([x + w / 2 for x in x_pos], p95_lat, width=w, label="Latencia P95 (ms)", color="#DC2626")
    ax1.set_xticks(x_pos)
    ax1.set_xticklabels(sites)
    ax1.set_title("Latencia de Red Media y P95 por Sitio", fontsize=11, fontweight="bold", pad=10)
    ax1.set_ylabel("Latencia (ms)")
    ax1.set_ylim(0, max(p95_lat) * 1.2)
    ax1.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax1.spines[["top", "right"]].set_visible(False)
    ax1.legend(frameon=False, fontsize=8.5)
    for bar in list(b_m) + list(b_p):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 2.0,
            f"{bar.get_height():.0f}",
            ha="center",
            fontsize=8,
            fontweight="bold",
            color="#0F172A",
        )

    site_breach = [site_data[k]["sla_breach_pct"] for k in sites]
    site_loss = [site_data[k]["mean_pkt_loss_pct"] for k in sites]
    s_colors = ["#DC2626" if k == "onprem-dc2" else "#334155" for k in sites]
    b_sb = ax2.bar(sites, site_breach, color=s_colors, width=0.52)
    ax2.set_title("Breach SLA y Pérdida de Paquetes por Sitio", fontsize=11, fontweight="bold", pad=10)
    ax2.set_ylabel("Tasa de Breach SLA (%)")
    ax2.set_ylim(0, max(site_breach) * 1.25)
    ax2.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax2.spines[["top", "right"]].set_visible(False)
    for bar, br, loss in zip(b_sb, site_breach, site_loss):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.2,
            f"{br:.1f}%\n(loss {loss:.2f}%)",
            ha="center",
            fontsize=8.5,
            fontweight="bold",
            color="#0F172A",
        )

    fig.tight_layout()
    fig.savefig(plots_dir / "02_site_latency_and_sla_breach.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    base = Path(__file__).resolve().parent
    summary = run_diagnostics(
        csv_path=base / "data" / "server_telemetry_incidents_2026.csv",
        output_dir=base / "output",
    )
    generate_plots(summary, base / "plots")
    print(
        f"Events: {summary['total_events']} | "
        f"SLA Compliance: {summary['sla_compliance_pct']}% | "
        f"Downtime: {summary['total_downtime_hrs']} hrs"
    )
