"""
EdTech Cohort Completion & Early Engagement EDA Pipeline.

Author: Julián E. De La Cruz Charles (@Blkphxenix)
Track: 07 — Exploratory Data Analysis & Statistical Analysis
"""

from __future__ import annotations

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


DATA_PATH = Path(__file__).parent / "data" / "edtech_learners_2026.csv"
PLOTS_DIR = Path(__file__).parent / "plots"

REQUIRED_COLUMNS = {
    "learner_id",
    "enrollment_cohort",
    "program_track",
    "modality",
    "weekly_study_hours",
    "first_14d_sessions",
    "modules_completed_pct",
    "tuition_usd",
    "completed",
    "refund_requested",
}


def load_and_validate(csv_path: Path = DATA_PATH) -> pd.DataFrame:
    """Load the EdTech cohort dataset, validate schema integrity, and add segments."""
    df = pd.read_csv(csv_path)
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    if df["learner_id"].duplicated().any():
        raise ValueError("Duplicate learner_id values detected in dataset.")

    df["onboarding_segment"] = df["first_14d_sessions"].apply(
        lambda s: "Low (<4 sessions)" if s < 4 else "Activated (>=4 sessions)"
    )
    df["completion_status"] = df["completed"].map(
        {0: "Non-Completed", 1: "Completed"}
    )
    return df


def compute_kpi_summary(df: pd.DataFrame) -> dict[str, float | int]:
    """Compute portfolio-wide completion, engagement, and tuition refund KPIs."""
    total_learners = len(df)
    completed_learners = int(df["completed"].sum())
    refund_count = int(df["refund_requested"].sum())
    gross_tuition = float(df["tuition_usd"].sum())
    refund_exposure = float(
        df.loc[df["refund_requested"] == 1, "tuition_usd"].sum()
    )

    return {
        "total_learners": total_learners,
        "completed_learners": completed_learners,
        "completion_rate_pct": round(100.0 * completed_learners / total_learners, 2),
        "refund_requests": refund_count,
        "refund_rate_pct": round(100.0 * refund_count / total_learners, 2),
        "gross_tuition_usd": round(gross_tuition, 2),
        "refund_exposure_usd": round(refund_exposure, 2),
        "net_tuition_usd": round(gross_tuition - refund_exposure, 2),
        "refund_exposure_pct": round(100.0 * refund_exposure / gross_tuition, 2),
        "median_study_hours": round(float(df["weekly_study_hours"].median()), 2),
        "p90_study_hours": round(float(df["weekly_study_hours"].quantile(0.90)), 2),
    }


def summarize_by_dimension(df: pd.DataFrame, column: str) -> pd.DataFrame:
    """Aggregate completion, refund exposure, and study-hour distribution by segment."""
    grouped = (
        df.groupby(column, observed=True)
        .agg(
            learners=("learner_id", "count"),
            completed=("completed", "sum"),
            completion_rate_pct=("completed", lambda s: round(100.0 * s.mean(), 2)),
            refunds=("refund_requested", "sum"),
            refund_rate_pct=("refund_requested", lambda s: round(100.0 * s.mean(), 2)),
            gross_tuition_usd=("tuition_usd", lambda s: round(s.sum(), 2)),
            median_hours=("weekly_study_hours", lambda s: round(s.median(), 2)),
            iqr_hours=(
                "weekly_study_hours",
                lambda s: round(float(s.quantile(0.75) - s.quantile(0.25)), 2),
            ),
            p90_hours=("weekly_study_hours", lambda s: round(float(s.quantile(0.90)), 2)),
            median_modules_pct=("modules_completed_pct", lambda s: round(s.median(), 2)),
        )
        .reset_index()
    )

    refund_sums = (
        df.loc[df["refund_requested"] == 1]
        .groupby(column, observed=True)["tuition_usd"]
        .sum()
        .round(2)
        .rename("refund_exposure_usd")
    )
    grouped = grouped.merge(refund_sums, on=column, how="left")
    grouped["refund_exposure_usd"] = grouped["refund_exposure_usd"].fillna(0.0)
    return grouped


def generate_plots(df: pd.DataFrame, plots_dir: Path = PLOTS_DIR) -> None:
    """Export 200-DPI EdTech onboarding activation, quarterly cohort erosion, and study-hour charts."""
    plots_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.sans-serif": "DejaVu Sans", "axes.edgecolor": "#CBD5E1"})

    # Chart 1: 14-Day Activation Lift & Quarterly Cohort Erosion
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.4), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")

    onb = summarize_by_dimension(df, "onboarding_segment").set_index("onboarding_segment")
    seg_order = ["Low (<4 sessions)", "Activated (>=4 sessions)"]
    onb = onb.reindex(seg_order).reset_index()
    x_pos = [0, 1]
    w = 0.34
    b_comp = ax1.bar(
        [x - w / 2 for x in x_pos],
        onb["completion_rate_pct"],
        width=w,
        label="Finalización (%)",
        color="#0F172A",
    )
    b_ref = ax1.bar(
        [x + w / 2 for x in x_pos],
        onb["refund_rate_pct"],
        width=w,
        label="Reembolso (%)",
        color="#DC2626",
    )
    ax1.set_xticks(x_pos)
    ax1.set_xticklabels(["< 4 sesiones\n(primeros 14d)", ">= 4 sesiones\n(primeros 14d)"])
    ax1.set_title("Impacto de Activación Temprana (14 Días)", fontsize=11, fontweight="bold", pad=10)
    ax1.set_ylabel("Porcentaje de Estudiantes (%)")
    ax1.set_ylim(0, 84)
    ax1.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax1.spines[["top", "right"]].set_visible(False)
    ax1.legend(frameon=False, fontsize=8.5)
    for bar in list(b_comp) + list(b_ref):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.4,
            f"{bar.get_height():.1f}%",
            ha="center",
            fontsize=8.5,
            fontweight="bold",
            color="#0F172A",
        )

    coh = summarize_by_dimension(df, "enrollment_cohort").sort_values("enrollment_cohort")
    ax2.plot(
        coh["enrollment_cohort"],
        coh["completion_rate_pct"],
        marker="o",
        linewidth=2.3,
        color="#0F172A",
        label="Tasa Finalización (%)",
    )
    ax2.plot(
        coh["enrollment_cohort"],
        coh["refund_rate_pct"],
        marker="s",
        linewidth=2.1,
        color="#DC2626",
        label="Tasa Reembolso (%)",
    )
    ax2.set_title("Evolución por Cohorte Trimestral (2026-Q1 a Q3)", fontsize=11, fontweight="bold", pad=10)
    ax2.set_ylabel("Porcentaje (%)")
    ax2.set_ylim(0, 74)
    ax2.grid(True, linestyle="--", alpha=0.45, color="#CBD5E1")
    ax2.spines[["top", "right"]].set_visible(False)
    ax2.legend(frameon=False, fontsize=8.5)
    for idx, (_, row) in enumerate(coh.iterrows()):
        ax2.text(
            idx,
            row["completion_rate_pct"] + 2.5,
            f"{row['completion_rate_pct']:.1f}%",
            ha="center",
            fontsize=8.5,
            fontweight="bold",
            color="#0F172A",
        )
        ax2.text(
            idx,
            row["refund_rate_pct"] + 2.5,
            f"{row['refund_rate_pct']:.1f}%",
            ha="center",
            fontsize=8.5,
            fontweight="bold",
            color="#991B1B",
        )

    fig.tight_layout()
    fig.savefig(plots_dir / "01_onboarding_activation_and_cohorts.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    # Chart 2: Modality Study Hours Distribution & Refund Exposure by Program Track
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.4), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")

    groups = [
        df.loc[(df["modality"] == "Live_Mentored") & (df["completed"] == 1), "weekly_study_hours"],
        df.loc[(df["modality"] == "Live_Mentored") & (df["completed"] == 0), "weekly_study_hours"],
        df.loc[(df["modality"] == "Self_Paced") & (df["completed"] == 1), "weekly_study_hours"],
        df.loc[(df["modality"] == "Self_Paced") & (df["completed"] == 0), "weekly_study_hours"],
    ]
    bp = ax1.boxplot(
        groups,
        tick_labels=["Live\nGraduado", "Live\nDesertor", "Self-Paced\nGraduado", "Self-Paced\nDesertor"],
        patch_artist=True,
        widths=0.5,
        medianprops={"color": "#FFFFFF", "linewidth": 1.8},
    )
    for patch, color in zip(bp["boxes"], ["#0F172A", "#64748B", "#1E293B", "#DC2626"]):
        patch.set_facecolor(color)
        patch.set_alpha(0.9)
    ax1.set_title("Dedicación Semanal por Modalidad y Resultado", fontsize=11, fontweight="bold", pad=10)
    ax1.set_ylabel("Horas de Estudio por Semana")
    ax1.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax1.spines[["top", "right"]].set_visible(False)

    trk = summarize_by_dimension(df, "program_track").sort_values("refund_exposure_usd", ascending=True)
    trk_k = trk["refund_exposure_usd"] / 1000.0
    hb = ax2.barh(trk["program_track"], trk_k, color="#334155", height=0.56)
    ax2.set_title("Exposición a Reembolsos por Ruta Técnica ($50.3k)", fontsize=11, fontweight="bold", pad=10)
    ax2.set_xlabel("Monto Reembolsado ($ miles USD)")
    ax2.set_xlim(0, trk_k.max() * 1.28)
    ax2.grid(axis="x", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax2.spines[["top", "right"]].set_visible(False)
    for bar, (_, row) in zip(hb, trk.iterrows()):
        val_k = row["refund_exposure_usd"] / 1000.0
        ax2.text(
            val_k + 0.3,
            bar.get_y() + bar.get_height() / 2,
            f"${val_k:.1f}k ({row['completion_rate_pct']:.0f}% grad.)",
            va="center",
            fontsize=8.3,
            fontweight="bold",
            color="#0F172A",
        )

    fig.tight_layout()
    fig.savefig(plots_dir / "02_study_hours_and_track_refunds.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    """Execute the full EdTech cohort completion and distribution EDA."""
    df = load_and_validate()
    kpis = compute_kpi_summary(df)
    generate_plots(df)

    print("=== EXECUTIVE KPI SUMMARY ===")
    for key, value in kpis.items():
        print(f"  {key}: {value}")

    dimensions = (
        "modality",
        "onboarding_segment",
        "enrollment_cohort",
        "program_track",
        "completion_status",
    )
    for dim in dimensions:
        print(f"\n=== METRICS BY {dim.upper()} ===")
        print(summarize_by_dimension(df, dim).to_string(index=False))


if __name__ == "__main__":
    main()
