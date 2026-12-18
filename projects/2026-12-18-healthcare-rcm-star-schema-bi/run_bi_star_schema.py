"""
Healthcare Outpatient Revenue Cycle & Payer Mix Star Schema BI Pipeline.

Loads the 5 Star Schema CSV tables from ./data/, validates dimensional integrity
in an in-memory SQLite Star Schema using ./sql/01_star_schema_ddl.sql, computes
all DAX-equivalent executive KPIs across Facility, Payer, Department, Denial Reason,
and Monthly Time-Intelligence slices, and writes structured outputs to ./output/.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
import pandas as pd


PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data"
SQL_PATH = PROJECT_DIR / "sql" / "01_star_schema_ddl.sql"
OUTPUT_DIR = PROJECT_DIR / "output"


def load_star_schema_tables(data_dir: Path) -> dict[str, pd.DataFrame]:
    """Load the four dimension tables and central fact table from CSV."""
    table_names = [
        "dim_date",
        "dim_facility",
        "dim_service_line",
        "dim_payer",
        "fact_patient_encounters",
    ]
    return {name: pd.read_csv(data_dir / f"{name}.csv") for name in table_names}


def validate_star_schema(tables: dict[str, pd.DataFrame]) -> dict[str, int]:
    """Verify grain uniqueness and zero orphan foreign keys across all dimensions."""
    fact = tables["fact_patient_encounters"]
    checks = {
        "duplicate_encounter_ids": int(fact["encounter_id"].duplicated().sum()),
        "orphan_date_keys": int((~fact["date_key"].isin(tables["dim_date"]["date_key"])).sum()),
        "orphan_facility_ids": int((~fact["facility_id"].isin(tables["dim_facility"]["facility_id"])).sum()),
        "orphan_service_ids": int((~fact["service_id"].isin(tables["dim_service_line"]["service_id"])).sum()),
        "orphan_payer_ids": int((~fact["payer_id"].isin(tables["dim_payer"]["payer_id"])).sum()),
    }
    if any(v > 0 for v in checks.values()):
        raise ValueError(f"Star Schema integrity check failed: {checks}")
    return checks


def compute_kpi_slice(df: pd.DataFrame, fixed_overhead: float = 0.0) -> dict[str, float | int]:
    """Compute DAX-equivalent RCM KPIs for an arbitrary slice of the enriched star table."""
    n = int(len(df))
    if n == 0:
        return {}

    gross = float(df["gross_charge"].sum())
    adj = float(df["contractual_adjustment"].sum())
    net_exp = float(df["net_expected_revenue"].sum())
    collected = float(df["collected_amount"].sum())
    direct_cost = float(df["direct_cost"].sum())
    denied_df = df[df["claim_status"] == "Denied"]
    denied_count = int(len(denied_df))
    denial_leakage = float((denied_df["net_expected_revenue"] - denied_df["collected_amount"]).sum())
    contrib = collected - direct_cost

    return {
        "encounters": n,
        "gross_charges": round(gross, 2),
        "contractual_adj": round(adj, 2),
        "net_expected_revenue": round(net_exp, 2),
        "collected_amount": round(collected, 2),
        "direct_cost": round(direct_cost, 2),
        "contribution_margin": round(contrib, 2),
        "contribution_pct": round((contrib / collected) * 100.0, 2) if collected else 0.0,
        "fixed_overhead": round(fixed_overhead, 2),
        "operating_margin": round(contrib - fixed_overhead, 2),
        "net_collection_rate": round((collected / net_exp) * 100.0, 2) if net_exp else 0.0,
        "denied_count": denied_count,
        "denial_rate_pct": round((denied_count / n) * 100.0, 2),
        "first_pass_yield_pct": round((int(df["first_pass_clean"].sum()) / n) * 100.0, 2),
        "avg_days_in_ar": round(float(df["days_in_ar"].mean()), 2),
        "denial_leakage_usd": round(denial_leakage, 2),
    }


def build_sqlite_warehouse(tables: dict[str, pd.DataFrame], sql_path: Path) -> pd.DataFrame:
    """Load CSV tables into SQLite enforcing DDL constraints and query the star view."""
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(sql_path.read_text(encoding="utf-8"))

    for table_name in ["dim_date", "dim_facility", "dim_service_line", "dim_payer", "fact_patient_encounters"]:
        tables[table_name].to_sql(table_name, conn, if_exists="append", index=False)

    enriched = pd.read_sql_query("SELECT * FROM vw_rcm_star_enriched", conn)
    conn.close()
    return enriched


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    tables = load_star_schema_tables(DATA_DIR)
    integrity = validate_star_schema(tables)
    enriched = build_sqlite_warehouse(tables, SQL_PATH)

    n_months = int(enriched["year_month"].nunique())
    total_overhead = float(tables["dim_facility"]["monthly_fixed_overhead"].sum()) * n_months
    global_kpis = compute_kpi_slice(enriched, fixed_overhead=total_overhead)

    # Dimension breakdowns
    fac_rows = []
    for _, fac in tables["dim_facility"].iterrows():
        sub = enriched[enriched["facility_id"] == fac["facility_id"]]
        k = compute_kpi_slice(sub, fixed_overhead=float(fac["monthly_fixed_overhead"]) * n_months)
        fac_rows.append({"facility_id": fac["facility_id"], "facility_name": fac["facility_name"], **k})
    pd.DataFrame(fac_rows).to_csv(OUTPUT_DIR / "kpi_by_facility.csv", index=False)

    payer_rows = []
    for _, pay in tables["dim_payer"].iterrows():
        sub = enriched[enriched["payer_id"] == pay["payer_id"]]
        k = compute_kpi_slice(sub)
        payer_rows.append({"payer_id": pay["payer_id"], "payer_name": pay["payer_name"], "payer_class": pay["payer_class"], **k})
    pd.DataFrame(payer_rows).to_csv(OUTPUT_DIR / "kpi_by_payer.csv", index=False)

    dept_rows = []
    for dept, sub in enriched.groupby("department", sort=False):
        k = compute_kpi_slice(sub)
        dept_rows.append({"department": dept, **k})
    pd.DataFrame(dept_rows).to_csv(OUTPUT_DIR / "kpi_by_department.csv", index=False)

    monthly_rows = []
    for ym, sub in enriched.groupby("year_month"):
        k = compute_kpi_slice(sub)
        monthly_rows.append({"year_month": ym, **k})
    monthly_df = pd.DataFrame(monthly_rows).sort_values("year_month").reset_index(drop=True)
    monthly_df["mom_collected_pct"] = (monthly_df["collected_amount"].pct_change() * 100.0).round(2)
    monthly_df["rolling_3m_avg_col"] = monthly_df["collected_amount"].rolling(3, min_periods=1).mean().round(2)
    monthly_df.to_csv(OUTPUT_DIR / "kpi_monthly_trend.csv", index=False)

    (OUTPUT_DIR / "global_kpi_summary.json").write_text(
        json.dumps({"integrity": integrity, "global_kpis": global_kpis}, indent=2),
        encoding="utf-8",
    )
    print("Star Schema BI validation passed:", integrity)
    print("Global Net Collection Rate %:", global_kpis["net_collection_rate"])
    print("Total Denial Leakage $:", global_kpis["denial_leakage_usd"])


if __name__ == "__main__":
    main()
