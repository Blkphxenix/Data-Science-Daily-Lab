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


if __name__ == "__main__":
    base = Path(__file__).resolve().parent
    summary = run_diagnostics(
        csv_path=base / "data" / "server_telemetry_incidents_2026.csv",
        output_dir=base / "output",
    )
    print(
        f"Events: {summary['total_events']} | "
        f"SLA Compliance: {summary['sla_compliance_pct']}% | "
        f"Downtime: {summary['total_downtime_hrs']} hrs"
    )
