"""Relational SQL Analytics Runner for Hospitality Revenue, Channel Yield & Guest RFM.

Loads normalized CSV tables into an in-memory SQLite database using the DDL in
`sql/01_schema_ddl.sql`, validates foreign-key integrity, executes analytical SQL
queries (`CTEs`, `NTILE(4)`, `LAG`, `RANK`, cumulative `SUM() OVER`), exports
structured CSV/JSON outputs, and renders 200-DPI diagnostic figures.
"""

from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SQL_DIR = BASE_DIR / "sql"
OUTPUT_DIR = BASE_DIR / "output"
PLOTS_DIR = BASE_DIR / "plots"


def load_csv_rows(csv_path: Path) -> list[dict[str, str]]:
    """Read UTF-8 CSV rows into a list of dictionaries."""
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def split_sql_statements(sql_text: str) -> list[str]:
    """Split a SQL script into executable semicolon-delimited statements."""
    statements: list[str] = []
    current: list[str] = []
    for line in sql_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue
        current.append(line)
        if stripped.endswith(";"):
            stmt = "\n".join(current).strip().rstrip(";")
            if stmt:
                statements.append(stmt)
            current = []
    leftover = "\n".join(current).strip().rstrip(";")
    if leftover:
        statements.append(leftover)
    return statements


def populate_database(conn: sqlite3.Connection) -> None:
    """Initialize relational schema from DDL and bulk-load dimension/fact CSVs."""
    ddl_sql = (SQL_DIR / "01_schema_ddl.sql").read_text(encoding="utf-8")
    conn.executescript(ddl_sql)

    properties = load_csv_rows(DATA_DIR / "dim_properties.csv")
    conn.executemany(
        """
        INSERT INTO dim_properties (
            property_id, property_name, property_tier, region, total_rooms, base_adr_usd
        )
        VALUES (
            :property_id, :property_name, :property_tier, :region, :total_rooms, :base_adr_usd
        )
        """,
        [
            {
                "property_id": r["property_id"],
                "property_name": r["property_name"],
                "property_tier": r["property_tier"],
                "region": r["region"],
                "total_rooms": int(r["total_rooms"]),
                "base_adr_usd": float(r["base_adr_usd"]),
            }
            for r in properties
        ],
    )

    channels = load_csv_rows(DATA_DIR / "dim_channels.csv")
    conn.executemany(
        """
        INSERT INTO dim_channels (
            channel_id, channel_name, channel_group, commission_rate, cancel_policy
        )
        VALUES (
            :channel_id, :channel_name, :channel_group, :commission_rate, :cancel_policy
        )
        """,
        [
            {
                "channel_id": r["channel_id"],
                "channel_name": r["channel_name"],
                "channel_group": r["channel_group"],
                "commission_rate": float(r["commission_rate"]),
                "cancel_policy": r["cancel_policy"],
            }
            for r in channels
        ],
    )

    guests = load_csv_rows(DATA_DIR / "dim_guests.csv")
    conn.executemany(
        """
        INSERT INTO dim_guests (
            guest_id, guest_name, loyalty_tier, guest_segment, country, cohort_month
        )
        VALUES (
            :guest_id, :guest_name, :loyalty_tier, :guest_segment, :country, :cohort_month
        )
        """,
        guests,
    )

    reservations = load_csv_rows(DATA_DIR / "fact_reservations_2026.csv")
    conn.executemany(
        """
        INSERT INTO fact_reservations (
            reservation_id, booking_date, checkin_date, guest_id, property_id, channel_id,
            nights_booked, rooms_count, booking_lead_days, adr_usd,
            booked_gross_revenue, realized_room_revenue, ancillary_revenue,
            commission_cost, net_revenue, lost_revenue,
            reservation_status, cancellation_flag, guest_nps
        )
        VALUES (
            :reservation_id, :booking_date, :checkin_date, :guest_id, :property_id, :channel_id,
            :nights_booked, :rooms_count, :booking_lead_days, :adr_usd,
            :booked_gross_revenue, :realized_room_revenue, :ancillary_revenue,
            :commission_cost, :net_revenue, :lost_revenue,
            :reservation_status, :cancellation_flag, :guest_nps
        )
        """,
        [
            {
                "reservation_id": r["reservation_id"],
                "booking_date": r["booking_date"],
                "checkin_date": r["checkin_date"],
                "guest_id": r["guest_id"],
                "property_id": r["property_id"],
                "channel_id": r["channel_id"],
                "nights_booked": int(r["nights_booked"]),
                "rooms_count": int(r["rooms_count"]),
                "booking_lead_days": int(r["booking_lead_days"]),
                "adr_usd": float(r["adr_usd"]),
                "booked_gross_revenue": float(r["booked_gross_revenue"]),
                "realized_room_revenue": float(r["realized_room_revenue"]),
                "ancillary_revenue": float(r["ancillary_revenue"]),
                "commission_cost": float(r["commission_cost"]),
                "net_revenue": float(r["net_revenue"]),
                "lost_revenue": float(r["lost_revenue"]),
                "reservation_status": r["reservation_status"],
                "cancellation_flag": int(r["cancellation_flag"]),
                "guest_nps": int(r["guest_nps"]) if str(r["guest_nps"]).strip() else None,
            }
            for r in reservations
        ],
    )
    conn.commit()


def fetch_dicts(conn: sqlite3.Connection, sql: str) -> list[dict[str, Any]]:
    """Execute a SELECT statement and return rows as dictionaries."""
    cursor = conn.execute(sql)
    columns = [desc[0] for desc in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    """Export list of row dictionaries to UTF-8 CSV."""
    if not rows:
        return
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def generate_plots(
    rfm_summary: list[dict[str, Any]],
    channel_summary: list[dict[str, Any]],
    pair_pareto: list[dict[str, Any]],
    monthly_trend: list[dict[str, Any]],
    plots_dir: Path = PLOTS_DIR,
) -> None:
    """Export two 200-DPI 2-panel diagnostic figures under ./plots/."""
    plots_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.sans-serif": "DejaVu Sans", "axes.edgecolor": "#CBD5E1"})

    # Figure 1: Guest RFM Revenue vs Cancellation Rate & Channel Net Capture vs Leakage
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.6), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")

    seg_order = ["Champions", "Loyal_Guests", "At_Risk", "Hibernating"]
    rfm_map = {r["rfm_segment"]: r for r in rfm_summary}
    segs = [s for s in seg_order if s in rfm_map]
    rev_k = [float(rfm_map[s]["total_net_revenue"]) / 1000.0 for s in segs]
    cancel_pct = [float(rfm_map[s]["cancellation_rate_pct"]) for s in segs]
    bar_colors_1 = ["#0F172A", "#334155", "#64748B", "#DC2626"]

    bars1 = ax1.bar(segs, rev_k, color=bar_colors_1[: len(segs)], width=0.52)
    ax1.set_title("Guest RFM Net Revenue & Cancellation Rate", fontsize=10.5, fontweight="bold", pad=10, color="#0F172A")
    ax1.set_ylabel("Net Revenue ($k USD)", fontsize=9.2, color="#334155")
    ax1.set_ylim(0, max(rev_k) * 1.26)
    ax1.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax1.spines[["top", "right"]].set_visible(False)
    ax1.tick_params(axis="x", labelsize=8.5)
    for bar, rk, cp in zip(bars1, rev_k, cancel_pct):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + max(rev_k) * 0.025,
            f"${rk:,.1f}k\n({cp:.1f}% cancel)",
            ha="center",
            fontsize=8.2,
            fontweight="bold",
            color="#0F172A",
        )

    chan_sorted = sorted(
        channel_summary,
        key=lambda r: float(r["lost_revenue"]) + float(r["commission_cost"]),
        reverse=True,
    )
    ch_ids = [r["channel_id"] for r in chan_sorted]
    ch_leak_k = [(float(r["lost_revenue"]) + float(r["commission_cost"])) / 1000.0 for r in chan_sorted]
    ch_yield = [float(r["net_capture_vs_booked_pct"]) for r in chan_sorted]
    ch_colors = ["#DC2626" if r["channel_group"] == "OTA" else "#334155" for r in chan_sorted]

    bars2 = ax2.bar(ch_ids, ch_leak_k, color=ch_colors, width=0.52)
    ax2.set_title("Revenue Leakage (Cancels + Commissions) by Channel", fontsize=10.5, fontweight="bold", pad=10, color="#0F172A")
    ax2.set_ylabel("Total Leakage ($k USD)", fontsize=9.2, color="#334155")
    ax2.set_ylim(0, max(ch_leak_k) * 1.26)
    ax2.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax2.spines[["top", "right"]].set_visible(False)
    ax2.tick_params(axis="x", labelsize=8.5)
    for bar, lk, yld in zip(bars2, ch_leak_k, ch_yield):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + max(ch_leak_k) * 0.025,
            f"${lk:.1f}k\n({yld:.1f}% capture)",
            ha="center",
            fontsize=8.2,
            fontweight="bold",
            color="#0F172A",
        )

    fig.tight_layout()
    fig.savefig(plots_dir / "01_rfm_segments_and_channel_yield.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    # Figure 2: Top 6 Property x Channel Leakage Pareto & Monthly Net Revenue Rolling Trend
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.6), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")

    top_pairs = pair_pareto[:6][::-1]
    p_labels = [f"{r['property_id']} | {r['channel_id']} ({r['pareto_class']})" for r in top_pairs]
    p_leak_k = [float(r["total_leakage_usd"]) / 1000.0 for r in top_pairs]
    p_colors = ["#DC2626" if r["channel_group"] == "OTA" else "#334155" for r in top_pairs]

    hbars = ax1.barh(p_labels, p_leak_k, color=p_colors, height=0.56)
    ax1.set_title("Top 6 Property-Channel Leakage Hotspots", fontsize=10.5, fontweight="bold", pad=10, color="#0F172A")
    ax1.set_xlabel("Total Leakage: Cancels + Commissions ($k USD)", fontsize=9.0, color="#334155")
    ax1.set_xlim(0, max(p_leak_k) * 1.24)
    ax1.grid(axis="x", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax1.spines[["top", "right"]].set_visible(False)
    ax1.tick_params(axis="y", labelsize=8.3)
    for bar, val in zip(hbars, p_leak_k):
        ax1.text(
            bar.get_width() + max(p_leak_k) * 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"${val:.1f}k",
            va="center",
            fontsize=8.4,
            fontweight="bold",
            color="#0F172A",
        )

    months = [r["stay_month"] for r in monthly_trend]
    m_net_k = [float(r["net_revenue"]) / 1000.0 for r in monthly_trend]
    m_roll_k = [float(r["rolling_3m_avg_net_rev"]) / 1000.0 for r in monthly_trend]

    ax2.bar(months, m_net_k, color="#CBD5E1", width=0.52, label="Monthly Net Revenue ($k)")
    ax2.plot(months, m_roll_k, color="#0F172A", marker="o", linewidth=2.3, label="3M Rolling Avg ($k)")
    ax2.set_title("Monthly Net Revenue & 3-Month Rolling Avg", fontsize=10.5, fontweight="bold", pad=10, color="#0F172A")
    ax2.set_ylabel("Net Revenue ($k USD)", fontsize=9.2, color="#334155")
    ax2.set_ylim(0, max(m_net_k) * 1.24)
    ax2.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax2.spines[["top", "right"]].set_visible(False)
    ax2.tick_params(axis="x", labelsize=8.5)
    ax2.legend(frameon=False, fontsize=8.4, loc="upper right")
    for idx, (val, roll_val) in enumerate(zip(m_net_k, m_roll_k)):
        y_pos = val + max(m_net_k) * 0.028
        if abs(roll_val - y_pos) < max(m_net_k) * 0.06:
            y_pos = max(val, roll_val) + max(m_net_k) * 0.045
        ax2.text(
            idx,
            y_pos,
            f"${val:.1f}k",
            ha="center",
            fontsize=8.1,
            fontweight="bold",
            color="#0F172A",
        )

    fig.tight_layout()
    fig.savefig(plots_dir / "02_property_leakage_pareto_and_monthly_trend.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    """Execute hospitality SQL analytics pipeline and export verified results."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON;")

    try:
        populate_database(conn)
        fk_violations = conn.execute("PRAGMA foreign_key_check;").fetchall()
        if fk_violations:
            raise RuntimeError(f"Foreign key violations detected: {fk_violations}")

        rfm_queries = split_sql_statements(
            (SQL_DIR / "02_guest_rfm_and_cohort_retention.sql").read_text(encoding="utf-8")
        )
        yield_queries = split_sql_statements(
            (SQL_DIR / "03_channel_yield_and_property_inventory.sql").read_text(encoding="utf-8")
        )

        rfm_summary = fetch_dicts(conn, rfm_queries[0])
        cohort_retention = fetch_dicts(conn, rfm_queries[1])
        monthly_trend = fetch_dicts(conn, rfm_queries[2])

        channel_summary = fetch_dicts(conn, yield_queries[0])
        property_summary = fetch_dicts(conn, yield_queries[1])
        pair_pareto = fetch_dicts(conn, yield_queries[2])
        lead_time_summary = fetch_dicts(conn, yield_queries[3])

        global_kpis = fetch_dicts(
            conn,
            """
            SELECT
                COUNT(*) AS total_bookings,
                COUNT(DISTINCT guest_id) AS total_guests,
                SUM(CASE WHEN reservation_status = 'Checked_Out' THEN 1 ELSE 0 END) AS completed_stays,
                SUM(CASE WHEN reservation_status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled_bookings,
                SUM(CASE WHEN reservation_status = 'No_Show' THEN 1 ELSE 0 END) AS no_show_bookings,
                ROUND(100.0 * SUM(cancellation_flag) / COUNT(*), 2) AS cancellation_rate_pct,
                SUM(CASE WHEN reservation_status = 'Checked_Out' THEN nights_booked * rooms_count ELSE 0 END) AS realized_room_nights,
                ROUND(SUM(booked_gross_revenue), 2) AS booked_gross_revenue,
                ROUND(SUM(realized_room_revenue), 2) AS realized_room_revenue,
                ROUND(SUM(ancillary_revenue), 2) AS ancillary_revenue,
                ROUND(SUM(commission_cost), 2) AS commission_cost,
                ROUND(SUM(net_revenue), 2) AS net_revenue,
                ROUND(SUM(lost_revenue), 2) AS lost_cancellation_revenue,
                ROUND(SUM(lost_revenue + commission_cost), 2) AS total_leakage_usd,
                ROUND(100.0 * SUM(net_revenue) / SUM(booked_gross_revenue), 2) AS net_capture_vs_booked_pct,
                ROUND(AVG(guest_nps), 2) AS avg_guest_nps
            FROM fact_reservations
            """,
        )[0]

        write_csv(OUTPUT_DIR / "rfm_guest_segments.csv", rfm_summary)
        write_csv(OUTPUT_DIR / "channel_yield_summary.csv", channel_summary)
        write_csv(OUTPUT_DIR / "property_performance_summary.csv", property_summary)
        write_csv(OUTPUT_DIR / "property_channel_leakage_pareto.csv", pair_pareto)

        payload = {
            "foreign_key_violations": len(fk_violations),
            "global_kpis": global_kpis,
            "rfm_segments": rfm_summary,
            "cohort_retention": cohort_retention,
            "monthly_trend": monthly_trend,
            "channel_summary": channel_summary,
            "property_summary": property_summary,
            "lead_time_summary": lead_time_summary,
            "top_6_leakage_pairs": pair_pareto[:6],
        }
        (OUTPUT_DIR / "sql_analytics_summary.json").write_text(
            json.dumps(payload, indent=2), encoding="utf-8"
        )

        generate_plots(rfm_summary, channel_summary, pair_pareto, monthly_trend)

        print("=== GLOBAL HOSPITALITY SQL KPIs ===")
        print(json.dumps(global_kpis, indent=2))
        print("\n=== GUEST RFM SEGMENTS ===")
        for row in rfm_summary:
            print(row)
        print("\n=== CHANNEL NET YIELD ===")
        for row in channel_summary:
            print(row)
        print("\n=== PROPERTY PERFORMANCE ===")
        for row in property_summary:
            print(row)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
