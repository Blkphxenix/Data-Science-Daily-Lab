"""Relational SQL Analytics Runner for B2B Wholesale Supply Chain & RFM Case Study.

Loads normalized CSV tables into an in-memory SQLite database using the DDL in
`sql/01_schema_ddl.sql`, executes analytical SQL queries (`CTEs`, `NTILE(4)`,
`LAG`, cumulative Pareto `SUM() OVER`), and exports structured JSON/CSV outputs.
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


def parse_bool(value: str) -> int:
    """Convert CSV boolean text ('True'/'False') to SQLite integer flag (1/0)."""
    return 1 if str(value).strip().lower() in {"true", "1", "yes"} else 0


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
    """Initialize relational tables from DDL and bulk-load dimension/fact CSVs."""
    ddl_sql = (SQL_DIR / "01_schema_ddl.sql").read_text(encoding="utf-8")
    conn.executescript(ddl_sql)

    warehouses = load_csv_rows(DATA_DIR / "dim_warehouses.csv")
    conn.executemany(
        """
        INSERT INTO dim_warehouses (warehouse_id, warehouse_name, region, capacity_units)
        VALUES (:warehouse_id, :warehouse_name, :region, :capacity_units)
        """,
        [
            {
                "warehouse_id": r["warehouse_id"],
                "warehouse_name": r["warehouse_name"],
                "region": r["region"],
                "capacity_units": int(r["capacity_units"]),
            }
            for r in warehouses
        ],
    )

    products = load_csv_rows(DATA_DIR / "dim_products.csv")
    conn.executemany(
        """
        INSERT INTO dim_products (
            sku_id, sku_name, category, unit_cost, unit_price,
            reorder_point_units, safety_stock_units
        )
        VALUES (
            :sku_id, :sku_name, :category, :unit_cost, :unit_price,
            :reorder_point_units, :safety_stock_units
        )
        """,
        [
            {
                "sku_id": r["sku_id"],
                "sku_name": r["sku_name"],
                "category": r["category"],
                "unit_cost": float(r["unit_cost"]),
                "unit_price": float(r["unit_price"]),
                "reorder_point_units": int(r["reorder_point_units"]),
                "safety_stock_units": int(r["safety_stock_units"]),
            }
            for r in products
        ],
    )

    accounts = load_csv_rows(DATA_DIR / "dim_accounts.csv")
    conn.executemany(
        """
        INSERT INTO dim_accounts (
            account_id, account_name, segment_tier, industry, region, cohort_month
        )
        VALUES (
            :account_id, :account_name, :segment_tier, :industry, :region, :cohort_month
        )
        """,
        accounts,
    )

    orders = load_csv_rows(DATA_DIR / "fact_wholesale_orders_2026.csv")
    conn.executemany(
        """
        INSERT INTO fact_wholesale_orders (
            order_id, order_date, account_id, warehouse_id, sku_id,
            units_ordered, units_shipped, backorder_units, unit_price, unit_cost,
            gross_revenue, net_revenue, cogs, gross_margin, lead_time_days,
            on_time_delivery, stockout_flag, order_status
        )
        VALUES (
            :order_id, :order_date, :account_id, :warehouse_id, :sku_id,
            :units_ordered, :units_shipped, :backorder_units, :unit_price, :unit_cost,
            :gross_revenue, :net_revenue, :cogs, :gross_margin, :lead_time_days,
            :on_time_delivery, :stockout_flag, :order_status
        )
        """,
        [
            {
                "order_id": r["order_id"],
                "order_date": r["order_date"],
                "account_id": r["account_id"],
                "warehouse_id": r["warehouse_id"],
                "sku_id": r["sku_id"],
                "units_ordered": int(r["units_ordered"]),
                "units_shipped": int(r["units_shipped"]),
                "backorder_units": int(r["backorder_units"]),
                "unit_price": float(r["unit_price"]),
                "unit_cost": float(r["unit_cost"]),
                "gross_revenue": float(r["gross_revenue"]),
                "net_revenue": float(r["net_revenue"]),
                "cogs": float(r["cogs"]),
                "gross_margin": float(r["gross_margin"]),
                "lead_time_days": float(r["lead_time_days"]),
                "on_time_delivery": parse_bool(r["on_time_delivery"]),
                "stockout_flag": parse_bool(r["stockout_flag"]),
                "order_status": r["order_status"],
            }
            for r in orders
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
    warehouse_summary: list[dict[str, Any]],
    sku_pareto: list[dict[str, Any]],
    monthly_trend: list[dict[str, Any]],
    plots_dir: Path = PLOTS_DIR,
) -> None:
    """Export 200-DPI SQL analytics charts for RFM, warehouse stockouts, SKU Pareto, and MoM trend."""
    plots_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.sans-serif": "DejaVu Sans", "axes.edgecolor": "#CBD5E1"})

    # Chart 1: RFM Revenue vs Stockout Rate & Warehouse Lost Revenue
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.5), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")

    seg_order = ["Champions", "Loyal_Accounts", "At_Risk", "Hibernating"]
    rfm_map = {r["rfm_segment"]: r for r in rfm_summary}
    segs = [s for s in seg_order if s in rfm_map]
    rev_k = [float(rfm_map[s]["total_net_revenue"]) / 1000.0 for s in segs]
    stk_pct = [float(rfm_map[s]["segment_stockout_rate_pct"]) for s in segs]

    bars1 = ax1.bar(segs, rev_k, color=["#0F172A", "#1E293B", "#475569", "#94A3B8"], width=0.52)
    ax1.set_title("Ingreso Neto y Exposición a Stockouts por Segmento RFM", fontsize=10.5, fontweight="bold", pad=10)
    ax1.set_ylabel("Ingreso Neto ($ miles USD)")
    ax1.set_ylim(0, max(rev_k) * 1.24)
    ax1.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax1.spines[["top", "right"]].set_visible(False)
    ax1.tick_params(axis="x", labelsize=8.5)
    for bar, rk, sp in zip(bars1, rev_k, stk_pct):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 18,
            f"${rk:,.0f}k\n({sp:.1f}% stockout)",
            ha="center",
            fontsize=8.2,
            fontweight="bold",
            color="#0F172A",
        )

    wh_sorted = sorted(warehouse_summary, key=lambda r: float(r["lost_revenue"]), reverse=True)
    wh_ids = [r["warehouse_id"] for r in wh_sorted]
    wh_lost_k = [float(r["lost_revenue"]) / 1000.0 for r in wh_sorted]
    wh_otif = [float(r["otif_rate_pct"]) for r in wh_sorted]
    wh_colors = ["#DC2626" if w == "WH-SUR" else "#334155" for w in wh_ids]
    bars2 = ax2.bar(wh_ids, wh_lost_k, color=wh_colors, width=0.52)
    ax2.set_title("Ingreso Perdido por Desabasto y OTIF por Almacén", fontsize=10.5, fontweight="bold", pad=10)
    ax2.set_ylabel("Ingreso Perdido ($ miles USD)")
    ax2.set_ylim(0, max(wh_lost_k) * 1.25)
    ax2.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax2.spines[["top", "right"]].set_visible(False)
    for bar, lk, ot in zip(bars2, wh_lost_k, wh_otif):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.2,
            f"${lk:.1f}k\n(OTIF {ot:.1f}%)",
            ha="center",
            fontsize=8.5,
            fontweight="bold",
            color="#0F172A",
        )

    fig.tight_layout()
    fig.savefig(plots_dir / "01_rfm_segments_and_warehouse_loss.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    # Chart 2: Top 6 SKUs by Lost Revenue & Monthly Revenue Rolling 3M Trend
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.5), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")

    top_skus = sorted(sku_pareto, key=lambda r: float(r["lost_revenue"]), reverse=True)[:6][::-1]
    s_labels = [f"{r['sku_id']} ({r['abc_class']})" for r in top_skus]
    s_lost_k = [float(r["lost_revenue"]) / 1000.0 for r in top_skus]
    hbars = ax1.barh(s_labels, s_lost_k, color="#DC2626", height=0.58)
    ax1.set_title("Top 6 SKUs con Mayor Pérdida por Stockout", fontsize=10.5, fontweight="bold", pad=10)
    ax1.set_xlabel("Ingreso Perdido ($ miles USD)")
    ax1.set_xlim(0, max(s_lost_k) * 1.22)
    ax1.grid(axis="x", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax1.spines[["top", "right"]].set_visible(False)
    for bar, val in zip(hbars, s_lost_k):
        ax1.text(
            bar.get_width() + 0.6,
            bar.get_y() + bar.get_height() / 2,
            f"${val:.1f}k",
            va="center",
            fontsize=8.5,
            fontweight="bold",
            color="#0F172A",
        )

    months = [r["order_month"] for r in monthly_trend]
    m_net_k = [float(r["net_revenue"]) / 1000.0 for r in monthly_trend]
    m_roll_k = [float(r["rolling_3m_avg_revenue"]) / 1000.0 for r in monthly_trend]
    ax2.bar(months, m_net_k, color="#CBD5E1", width=0.52, label="Ingreso Neto Mensual ($k)")
    ax2.plot(months, m_roll_k, color="#0F172A", marker="o", linewidth=2.3, label="Promedio Móvil 3M ($k)")
    ax2.set_title("Tendencia Mensual de Ingresos y Promedio Móvil 3M", fontsize=10.5, fontweight="bold", pad=10)
    ax2.set_ylabel("Ingreso Neto ($ miles USD)")
    ax2.set_ylim(0, max(m_net_k) * 1.22)
    ax2.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax2.spines[["top", "right"]].set_visible(False)
    ax2.legend(frameon=False, fontsize=8.5)
    for idx, val in enumerate(m_net_k):
        ax2.text(idx, val + 7, f"${val:.0f}k", ha="center", fontsize=8, fontweight="bold", color="#1E293B")

    fig.tight_layout()
    fig.savefig(plots_dir / "02_sku_stockout_pareto_and_monthly_trend.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    """Run relational SQL analytics pipeline and export summary artifacts."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON;")

    try:
        populate_database(conn)

        rfm_queries = split_sql_statements(
            (SQL_DIR / "02_rfm_retention_analytics.sql").read_text(encoding="utf-8")
        )
        inv_queries = split_sql_statements(
            (SQL_DIR / "03_inventory_fillrate_window_analytics.sql").read_text(encoding="utf-8")
        )

        rfm_summary = fetch_dicts(conn, rfm_queries[0])
        cohort_retention = fetch_dicts(conn, rfm_queries[1])
        monthly_trend = fetch_dicts(conn, rfm_queries[2])

        warehouse_summary = fetch_dicts(conn, inv_queries[0])
        sku_pareto = fetch_dicts(conn, inv_queries[1])
        category_summary = fetch_dicts(conn, inv_queries[2])

        global_kpis = fetch_dicts(
            conn,
            """
            SELECT
                COUNT(*) AS total_orders,
                COUNT(DISTINCT account_id) AS total_accounts,
                ROUND(SUM(gross_revenue), 2) AS gross_revenue,
                ROUND(SUM(net_revenue), 2) AS net_revenue,
                ROUND(SUM(gross_revenue - net_revenue), 2) AS lost_revenue,
                ROUND(100.0 * SUM(gross_margin) / SUM(net_revenue), 2) AS gross_margin_pct,
                SUM(units_ordered) AS units_ordered,
                SUM(units_shipped) AS units_shipped,
                SUM(backorder_units) AS backorder_units,
                ROUND(100.0 * SUM(units_shipped) / SUM(units_ordered), 2) AS fill_rate_pct,
                SUM(stockout_flag) AS stockout_orders,
                ROUND(100.0 * SUM(stockout_flag) / COUNT(*), 2) AS stockout_rate_pct,
                ROUND(100.0 * SUM(on_time_delivery) / COUNT(*), 2) AS otif_rate_pct
            FROM fact_wholesale_orders
            """,
        )[0]

        write_csv(OUTPUT_DIR / "warehouse_fillrate_summary.csv", warehouse_summary)
        write_csv(OUTPUT_DIR / "sku_pareto_stockouts.csv", sku_pareto)

        payload = {
            "global_kpis": global_kpis,
            "rfm_segments": rfm_summary,
            "cohort_retention": cohort_retention,
            "monthly_trend": monthly_trend,
            "warehouse_summary": warehouse_summary,
            "category_summary": category_summary,
            "top_5_lost_revenue_skus": sku_pareto[:5],
        }
        (OUTPUT_DIR / "sql_analytics_summary.json").write_text(
            json.dumps(payload, indent=2), encoding="utf-8"
        )
        generate_plots(rfm_summary, warehouse_summary, sku_pareto, monthly_trend)

        print("=== GLOBAL SQL KPIs ===")
        print(json.dumps(global_kpis, indent=2))
        print("\n=== RFM SEGMENTS ===")
        for row in rfm_summary:
            print(row)
        print("\n=== WAREHOUSE FILL RATE ===")
        for row in warehouse_summary:
            print(row)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
