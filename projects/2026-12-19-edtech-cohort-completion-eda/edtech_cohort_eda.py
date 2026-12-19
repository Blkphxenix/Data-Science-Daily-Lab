"""
EdTech Cohort Completion & Early Engagement EDA Pipeline.

Author: Julián E. De La Cruz Charles (@Blkphxenix)
Track: 07 — Exploratory Data Analysis & Statistical Analysis
"""

from __future__ import annotations

from pathlib import Path
import pandas as pd


DATA_PATH = Path(__file__).parent / "data" / "edtech_learners_2026.csv"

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


def main() -> None:
    """Execute the full EdTech cohort completion and distribution EDA."""
    df = load_and_validate()
    kpis = compute_kpi_summary(df)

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
