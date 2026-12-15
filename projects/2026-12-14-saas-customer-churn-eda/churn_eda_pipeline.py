"""
B2B SaaS Customer Churn & Revenue Retention EDA Pipeline.

Author: Julián E. De La Cruz Charles (@Blkphxenix)
Track: 01 — Exploratory Data Analysis & Statistical Storytelling
"""

from __future__ import annotations

from pathlib import Path
import pandas as pd


DATA_PATH = Path(__file__).parent / "data" / "saas_customers_2026.csv"


def load_and_validate(csv_path: Path = DATA_PATH) -> pd.DataFrame:
    """Load the B2B SaaS customer dataset and validate schema integrity."""
    df = pd.read_csv(csv_path)
    required_cols = {
        "customer_id",
        "region",
        "plan_tier",
        "contract_type",
        "tenure_months",
        "Monthly_MRR_USD",
        "feature_adoption_pct",
        "support_tickets_90d",
        "churned",
    }
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    df["tenure_cohort"] = pd.cut(
        df["tenure_months"],
        bins=[0, 6, 12, 24, 120],
        labels=["1-6m", "7-12m", "13-24m", "25m+"],
    )
    df["adoption_segment"] = df["feature_adoption_pct"].apply(
        lambda pct: "Low (<45%)" if pct < 45 else "Activated (>=45%)"
    )
    return df


def compute_kpi_summary(df: pd.DataFrame) -> dict[str, float]:
    """Compute executive customer and revenue retention metrics."""
    total_accounts = len(df)
    churned_accounts = int(df["churned"].sum())
    total_mrr = float(df["Monthly_MRR_USD"].sum())
    churned_mrr = float(df.loc[df["churned"] == 1, "Monthly_MRR_USD"].sum())

    return {
        "total_accounts": total_accounts,
        "churned_accounts": churned_accounts,
        "logo_churn_pct": round(100.0 * churned_accounts / total_accounts, 2),
        "total_mrr_usd": round(total_mrr, 2),
        "mrr_at_risk_usd": round(churned_mrr, 2),
        "revenue_churn_pct": round(100.0 * churned_mrr / total_mrr, 2),
    }


def summarize_by_dimension(df: pd.DataFrame, column: str) -> pd.DataFrame:
    """Aggregate sample size, churn rate, and MRR exposure across a dimension."""
    grouped = (
        df.groupby(column, observed=True)
        .agg(
            accounts=("customer_id", "count"),
            churned=("churned", "sum"),
            churn_rate_pct=("churned", lambda s: round(100.0 * s.mean(), 2)),
            total_mrr_usd=("Monthly_MRR_USD", lambda s: round(s.sum(), 2)),
        )
        .reset_index()
    )
    return grouped


def main() -> None:
    """Execute the full SaaS churn diagnostic summary."""
    df = load_and_validate()
    kpis = compute_kpi_summary(df)

    print("=== EXECUTIVE KPI SUMMARY ===")
    for key, value in kpis.items():
        print(f"  {key}: {value}")

    for dim in ("contract_type", "adoption_segment", "tenure_cohort", "plan_tier"):
        print(f"\n=== CHURN BY {dim.upper()} ===")
        print(summarize_by_dimension(df, dim).to_string(index=False))


if __name__ == "__main__":
    main()
