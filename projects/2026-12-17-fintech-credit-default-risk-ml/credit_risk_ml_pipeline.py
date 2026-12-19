"""
FinTech Credit Default Risk Scoring & Threshold Optimization ML Pipeline.

Author: Julián E. De La Cruz Charles (@Blkphxenix)
Track: 05 — Applied Machine Learning
"""

from __future__ import annotations

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


DATA_PATH = Path(__file__).parent / "data" / "fintech_loan_applications_2026.csv"
OUTPUT_DIR = Path(__file__).parent / "output"
PLOTS_DIR = Path(__file__).parent / "plots"

NUMERIC_FEATURES = [
    "credit_score",
    "dti_pct",
    "credit_utilization_pct",
    "delinquencies_24m",
    "employment_years",
    "loan_to_income_ratio",
    "term_months",
]
CATEGORICAL_FEATURES = ["channel", "loan_purpose"]

LGD_RATE = 0.65
NIM_RATE = 0.14


def load_and_validate(csv_path: Path = DATA_PATH) -> pd.DataFrame:
    """Load loan application records, validate schema, and engineer ratio features."""
    df = pd.read_csv(csv_path)
    required_cols = {
        "application_id",
        "application_month",
        "channel",
        "loan_purpose",
        "credit_score",
        "annual_income_usd",
        "loan_amount_usd",
        "term_months",
        "dti_pct",
        "credit_utilization_pct",
        "delinquencies_24m",
        "employment_years",
        "default_flag",
    }
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    df = df.sort_values("application_id").reset_index(drop=True)
    df["loan_to_income_ratio"] = df["loan_amount_usd"] / df["annual_income_usd"]
    return df


def split_deterministic(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Create the deterministic 80/20 evaluation split (every 5th row in test)."""
    test_mask = np.arange(len(df)) % 5 == 4
    return df.loc[~test_mask].copy(), df.loc[test_mask].copy()


def build_preprocessor() -> ColumnTransformer:
    """Build column preprocessing pipeline for numeric and categorical predictors."""
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            ("cat", OneHotEncoder(drop="first", handle_unknown="ignore"), CATEGORICAL_FEATURES),
        ]
    )


def build_models() -> dict[str, Pipeline]:
    """Construct benchmark Scikit-Learn classification pipelines."""
    specs = {
        "LogisticRegression": LogisticRegression(C=1.0, max_iter=1000, random_state=42),
        "RandomForestClassifier": RandomForestClassifier(
            n_estimators=300, max_depth=7, min_samples_leaf=8, random_state=42
        ),
        "GradientBoostingClassifier": GradientBoostingClassifier(
            n_estimators=200, learning_rate=0.05, max_depth=3, random_state=42
        ),
    }
    return {
        name: Pipeline(steps=[("prep", build_preprocessor()), ("clf", estimator)])
        for name, estimator in specs.items()
    }


def evaluate_threshold_economics(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    loan_amounts: np.ndarray,
    thresholds: tuple[float, ...] = (0.50, 0.35, 0.30, 0.25, 0.20),
) -> pd.DataFrame:
    """Evaluate classification and portfolio profit metrics across PD cutoffs."""
    rows: list[dict[str, float | int]] = []
    for threshold in thresholds:
        y_pred = (y_prob >= threshold).astype(int)
        tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()

        good_approved_principal = float(loan_amounts[(y_pred == 0) & (y_true == 0)].sum())
        missed_default_principal = float(loan_amounts[(y_pred == 0) & (y_true == 1)].sum())
        credit_loss = missed_default_principal * LGD_RATE
        net_profit = good_approved_principal * NIM_RATE - credit_loss

        rows.append(
            {
                "threshold": threshold,
                "tp": int(tp),
                "fp": int(fp),
                "tn": int(tn),
                "fn": int(fn),
                "precision": round(precision_score(y_true, y_pred, zero_division=0), 4),
                "recall": round(recall_score(y_true, y_pred, zero_division=0), 4),
                "f1_score": round(f1_score(y_true, y_pred, zero_division=0), 4),
                "credit_loss_usd": round(credit_loss, 2),
                "net_profit_usd": round(net_profit, 2),
            }
        )
    return pd.DataFrame(rows)


def extract_logistic_drivers(logistic_pipe: Pipeline) -> pd.DataFrame:
    """Extract standardized log-odds coefficients and odds ratios."""
    prep: ColumnTransformer = logistic_pipe.named_steps["prep"]
    clf: LogisticRegression = logistic_pipe.named_steps["clf"]
    feature_names = prep.get_feature_names_out()
    coefs = clf.coef_[0]

    drivers = pd.DataFrame(
        {
            "feature": feature_names,
            "beta_log_odds": np.round(coefs, 4),
            "odds_ratio": np.round(np.exp(coefs), 3),
            "abs_beta": np.abs(coefs),
        }
    )
    return drivers.sort_values("abs_beta", ascending=False).drop(columns=["abs_beta"])


def generate_plots(
    df: pd.DataFrame,
    y_test: np.ndarray,
    test_amounts: np.ndarray,
    model_probs: dict[str, np.ndarray],
    drivers_df: pd.DataFrame,
    plots_dir: Path = PLOTS_DIR,
) -> None:
    """Export 200-DPI ROC curves, threshold profit optimization curve, and standardized drivers."""
    plots_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.sans-serif": "DejaVu Sans", "axes.edgecolor": "#CBD5E1"})

    # Chart 1: ROC Benchmark & Portfolio Net Profit Optimization across Thresholds
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.5), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")

    palette = {
        "LogisticRegression": ("#DC2626", 2.4),
        "GradientBoostingClassifier": ("#1E293B", 1.8),
        "RandomForestClassifier": ("#64748B", 1.8),
    }
    for name, probs in model_probs.items():
        fpr, tpr, _ = roc_curve(y_test, probs)
        auc_val = roc_auc_score(y_test, probs)
        color, lw = palette.get(name, ("#334155", 1.8))
        ax1.plot(fpr, tpr, color=color, linewidth=lw, label=f"{name} (AUC = {auc_val:.4f})")
    ax1.plot([0, 1], [0, 1], linestyle="--", color="#94A3B8", linewidth=1.1)
    ax1.set_title("Curvas ROC en Muestra de Prueba (n=160)", fontsize=11, fontweight="bold", pad=10)
    ax1.set_xlabel("False Positive Rate (1 - Especificidad)")
    ax1.set_ylabel("True Positive Rate (Recall)")
    ax1.grid(True, linestyle="--", alpha=0.45, color="#CBD5E1")
    ax1.spines[["top", "right"]].set_visible(False)
    ax1.legend(frameon=False, fontsize=8.2, loc="lower right")

    grid_t = (0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60)
    curve_df = evaluate_threshold_economics(y_test, model_probs["LogisticRegression"], test_amounts, thresholds=grid_t)
    ax2.plot(
        curve_df["threshold"],
        curve_df["net_profit_usd"] / 1000.0,
        color="#0F172A",
        marker="o",
        markersize=4.5,
        linewidth=2.2,
        label="Utilidad Neta ($k)",
    )
    ax2.axvline(0.25, color="#DC2626", linestyle="--", linewidth=1.6, label="Óptimo t=0.25 ($174.9k)")
    ax2.axvline(0.50, color="#64748B", linestyle=":", linewidth=1.5, label="Estándar t=0.50 ($143.8k)")
    ax2.set_title("Optimización Económica del Punto de Corte (NIM - LGD)", fontsize=11, fontweight="bold", pad=10)
    ax2.set_xlabel("Umbral de Probabilidad de Default (PD >= t)")
    ax2.set_ylabel("Utilidad Neta del Portafolio ($ miles USD)")
    ax2.grid(True, linestyle="--", alpha=0.45, color="#CBD5E1")
    ax2.spines[["top", "right"]].set_visible(False)
    ax2.legend(frameon=False, fontsize=8.2, loc="lower left")

    fig.tight_layout()
    fig.savefig(plots_dir / "01_roc_curves_and_threshold_profit.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    # Chart 2: Standardized Logistic Risk Drivers & Credit Score Tier Default Exposure
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.5), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")

    top_drv = drivers_df.head(7).iloc[::-1]
    clean_names = [
        f.replace("num__", "").replace("cat__loan_purpose_", "purpose:").replace("cat__channel_", "channel:")
        for f in top_drv["feature"]
    ]
    d_colors = ["#DC2626" if b > 0 else "#1E293B" for b in top_drv["beta_log_odds"]]
    hbars = ax1.barh(clean_names, top_drv["beta_log_odds"], color=d_colors, height=0.6)
    ax1.axvline(0, color="#475569", linewidth=1.0)
    ax1.set_title("Impulsores Estandarizados de Riesgo (Log-Odds β)", fontsize=10.5, fontweight="bold", pad=10)
    ax1.set_xlabel("Coeficiente Estandarizado (β)")
    ax1.set_xlim(min(top_drv["beta_log_odds"]) * 1.25, max(top_drv["beta_log_odds"]) * 1.28)
    ax1.grid(axis="x", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax1.spines[["top", "right"]].set_visible(False)
    for bar, val in zip(hbars, top_drv["beta_log_odds"]):
        offset = 0.04 if val >= 0 else -0.04
        ha = "left" if val >= 0 else "right"
        ax1.text(
            val + offset,
            bar.get_y() + bar.get_height() / 2,
            f"{val:+.2f}",
            va="center",
            ha=ha,
            fontsize=8.3,
            fontweight="bold",
            color="#0F172A",
        )

    tier_df = df.copy()
    tier_df["score_tier"] = pd.cut(
        tier_df["credit_score"],
        bins=[0, 619, 679, 739, 900],
        labels=["Subprime\n(<620)", "Near-Prime\n(620-679)", "Prime\n(680-739)", "Super-Prime\n(740+)"],
    )
    t_sum = (
        tier_df.groupby("score_tier", observed=True)
        .agg(
            default_pct=("default_flag", lambda s: 100.0 * s.mean()),
            default_cap_m=(
                "loan_amount_usd",
                lambda s: s[tier_df.loc[s.index, "default_flag"] == 1].sum() / 1_000_000.0,
            ),
        )
        .reset_index()
    )
    bars2 = ax2.bar(
        t_sum["score_tier"].astype(str),
        t_sum["default_pct"],
        color=["#DC2626", "#EA580C", "#334155", "#0F172A"],
        width=0.52,
    )
    ax2.set_title("Tasa de Default y Capital Expuesto por Tramo de Score", fontsize=10.5, fontweight="bold", pad=10)
    ax2.set_ylabel("Tasa de Default (%)")
    ax2.set_ylim(0, max(t_sum["default_pct"]) * 1.24)
    ax2.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax2.spines[["top", "right"]].set_visible(False)
    for bar, (_, row) in zip(bars2, t_sum.iterrows()):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.5,
            f"{row['default_pct']:.1f}%\n(${row['default_cap_m']:.2f}M)",
            ha="center",
            fontsize=8.3,
            fontweight="bold",
            color="#0F172A",
        )

    fig.tight_layout()
    fig.savefig(plots_dir / "02_feature_drivers_and_score_tiers.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    """Run training, model comparison, threshold optimization, and artifact export."""
    df = load_and_validate()
    train_df, test_df = split_deterministic(df)

    feature_cols = NUMERIC_FEATURES + CATEGORICAL_FEATURES
    x_train, y_train = train_df[feature_cols], train_df["default_flag"].to_numpy()
    x_test, y_test = test_df[feature_cols], test_df["default_flag"].to_numpy()
    test_amounts = test_df["loan_amount_usd"].to_numpy(dtype=float)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    pipelines = build_models()
    comparison_rows: list[dict[str, float | str]] = []
    model_probs: dict[str, np.ndarray] = {}

    for name, pipe in pipelines.items():
        pipe.fit(x_train, y_train)
        probs = pipe.predict_proba(x_test)[:, 1]
        model_probs[name] = probs
        preds_default = (probs >= 0.50).astype(int)
        comparison_rows.append(
            {
                "model": name,
                "roc_auc": round(roc_auc_score(y_test, probs), 4),
                "pr_auc": round(average_precision_score(y_test, probs), 4),
                "brier_score": round(brier_score_loss(y_test, probs), 4),
                "precision_at_0_50": round(precision_score(y_test, preds_default, zero_division=0), 4),
                "recall_at_0_50": round(recall_score(y_test, preds_default, zero_division=0), 4),
                "f1_at_0_50": round(f1_score(y_test, preds_default, zero_division=0), 4),
            }
        )

    comparison_df = pd.DataFrame(comparison_rows).sort_values("roc_auc", ascending=False)
    comparison_df.to_csv(OUTPUT_DIR / "model_comparison.csv", index=False)

    logistic_probs = pipelines["LogisticRegression"].predict_proba(x_test)[:, 1]
    threshold_df = evaluate_threshold_economics(y_test, logistic_probs, test_amounts)
    threshold_df.to_csv(OUTPUT_DIR / "threshold_economics.csv", index=False)

    drivers_df = extract_logistic_drivers(pipelines["LogisticRegression"])
    drivers_df.to_csv(OUTPUT_DIR / "feature_drivers.csv", index=False)
    generate_plots(df, y_test, test_amounts, model_probs, drivers_df)

    print("=== MODEL COMPARISON (80/20 TEST SPLIT) ===")
    print(comparison_df.to_string(index=False))
    print("\n=== LOGISTIC REGRESSION THRESHOLD ECONOMICS ===")
    print(threshold_df.to_string(index=False))
    print("\n=== TOP STANDARDIZED RISK DRIVERS ===")
    print(drivers_df.to_string(index=False))


if __name__ == "__main__":
    main()
