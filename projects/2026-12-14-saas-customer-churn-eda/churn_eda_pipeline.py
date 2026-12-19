"""
B2B SaaS Customer Churn & Revenue Retention EDA Pipeline.

Author: Julián E. De La Cruz Charles (@Blkphxenix)
Track: 01 — Exploratory Data Analysis & Statistical Storytelling
"""

from __future__ import annotations

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


DATA_PATH = Path(__file__).parent / "data" / "saas_customers_2026.csv"
PLOTS_DIR = Path(__file__).parent / "plots"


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


def generate_plots(df: pd.DataFrame, plots_dir: Path = PLOTS_DIR) -> None:
    """Export 200-DPI diagnostic charts for contract, tenure, and adoption churn drivers."""
    plots_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.sans-serif": "DejaVu Sans", "axes.edgecolor": "#CBD5E1"})

    # Chart 1: Contract Type & Tenure Cohort Churn Cliff
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.4), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")

    contract_df = summarize_by_dimension(df, "contract_type").sort_values(
        "churn_rate_pct", ascending=False
    )
    colors_c = ["#DC2626" if r > 25 else "#1E293B" for r in contract_df["churn_rate_pct"]]
    bars1 = ax1.bar(
        contract_df["contract_type"],
        contract_df["churn_rate_pct"],
        color=colors_c,
        width=0.52,
    )
    ax1.set_title("Tasa de Churn por Tipo de Contrato", fontsize=11, fontweight="bold", pad=10)
    ax1.set_ylabel("Churn de Cuentas (%)")
    ax1.set_ylim(0, 46)
    ax1.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax1.spines[["top", "right"]].set_visible(False)
    for bar, (_, row) in zip(bars1, contract_df.iterrows()):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.0,
            f"{row['churn_rate_pct']:.2f}%\n(n={int(row['accounts'])})",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
            color="#0F172A",
        )

    tenure_df = summarize_by_dimension(df, "tenure_cohort")
    bars2 = ax2.bar(
        tenure_df["tenure_cohort"].astype(str),
        tenure_df["churn_rate_pct"],
        color=["#DC2626", "#EA580C", "#334155", "#0F172A"],
        width=0.58,
    )
    ax2.set_title("Curva de Churn por Antigüedad (Onboarding Cliff)", fontsize=11, fontweight="bold", pad=10)
    ax2.set_ylabel("Churn de Cuentas (%)")
    ax2.set_xlabel("Cohorte de Antigüedad (Meses)")
    ax2.set_ylim(0, 58)
    ax2.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax2.spines[["top", "right"]].set_visible(False)
    for bar, (_, row) in zip(bars2, tenure_df.iterrows()):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.0,
            f"{row['churn_rate_pct']:.1f}%",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
            color="#0F172A",
        )

    fig.tight_layout()
    fig.savefig(plots_dir / "01_contract_and_tenure_churn.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    # Chart 2: Feature Adoption Threshold & Plan Tier MRR Exposure
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.4), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")

    bins = [0, 45, 60, 75, 101]
    labels = ["<45%", "45-59%", "60-74%", "75%+"]
    ad_df = df.copy()
    ad_df["adoption_bin"] = pd.cut(ad_df["feature_adoption_pct"], bins=bins, labels=labels, right=False)
    ad_summary = (
        ad_df.groupby("adoption_bin", observed=True)
        .agg(churn_pct=("churned", lambda s: 100.0 * s.mean()), n=("customer_id", "count"))
        .reset_index()
    )
    ax1.plot(
        ad_summary["adoption_bin"].astype(str),
        ad_summary["churn_pct"],
        marker="o",
        linewidth=2.4,
        markersize=7,
        color="#DC2626",
    )
    ax1.axvline(x=0.5, color="#1E293B", linestyle="--", linewidth=1.4, label="Umbral crítico (45%)")
    ax1.set_title("Riesgo de Churn según Adopción Funcional", fontsize=11, fontweight="bold", pad=10)
    ax1.set_ylabel("Tasa de Churn (%)")
    ax1.set_xlabel("Tramo de Adopción de Producto")
    ax1.set_ylim(0, max(ad_summary["churn_pct"]) + 14)
    ax1.grid(True, linestyle="--", alpha=0.45, color="#CBD5E1")
    ax1.spines[["top", "right"]].set_visible(False)
    ax1.legend(frameon=False, fontsize=8.5)
    for idx, row in ad_summary.iterrows():
        ax1.text(
            idx,
            row["churn_pct"] + 2.2,
            f"{row['churn_pct']:.1f}%",
            ha="center",
            fontsize=8.5,
            fontweight="bold",
            color="#0F172A",
        )

    plan_order = ["Starter", "Growth", "Enterprise"]
    plan_df = (
        df.groupby("plan_tier", observed=True)
        .agg(
            retained_mrr=("Monthly_MRR_USD", lambda s: s[df.loc[s.index, "churned"] == 0].sum() / 1000.0),
            churned_mrr=("Monthly_MRR_USD", lambda s: s[df.loc[s.index, "churned"] == 1].sum() / 1000.0),
            churn_pct=("churned", lambda s: 100.0 * s.mean()),
        )
        .reindex(plan_order)
        .reset_index()
    )
    ax2.bar(plan_df["plan_tier"], plan_df["retained_mrr"], label="MRR Retenido ($k)", color="#1E293B", width=0.52)
    ax2.bar(
        plan_df["plan_tier"],
        plan_df["churned_mrr"],
        bottom=plan_df["retained_mrr"],
        label="MRR Perdido ($k)",
        color="#DC2626",
        width=0.52,
    )
    ax2.set_title("Exposición de MRR Mensual por Nivel de Plan", fontsize=11, fontweight="bold", pad=10)
    ax2.set_ylabel("MRR Mensual ($ miles USD)")
    ax2.set_ylim(0, (plan_df["retained_mrr"] + plan_df["churned_mrr"]).max() * 1.22)
    ax2.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax2.spines[["top", "right"]].set_visible(False)
    ax2.legend(frameon=False, fontsize=8.5, loc="upper left")
    for idx, row in plan_df.iterrows():
        total_h = row["retained_mrr"] + row["churned_mrr"]
        ax2.text(
            idx,
            total_h + 1.8,
            f"-${row['churned_mrr']:.1f}k\n({row['churn_pct']:.1f}% churn)",
            ha="center",
            fontsize=8.5,
            fontweight="bold",
            color="#991B1B",
        )

    fig.tight_layout()
    fig.savefig(plots_dir / "02_adoption_threshold_and_mrr.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    """Execute the full SaaS churn diagnostic summary."""
    df = load_and_validate()
    kpis = compute_kpi_summary(df)
    generate_plots(df)

    print("=== EXECUTIVE KPI SUMMARY ===")
    for key, value in kpis.items():
        print(f"  {key}: {value}")

    for dim in ("contract_type", "adoption_segment", "tenure_cohort", "plan_tier"):
        print(f"\n=== CHURN BY {dim.upper()} ===")
        print(summarize_by_dimension(df, dim).to_string(index=False))


if __name__ == "__main__":
    main()
