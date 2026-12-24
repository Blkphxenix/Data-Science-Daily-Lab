"""
Industrial Predictive Maintenance & Downtime Risk ML Pipeline.

Trains and benchmarks Scikit-Learn classifiers to predict 7-day unplanned equipment
failures, extracts standardized feature drivers, optimizes classification cutoff
against asymmetric preventive vs. breakdown costs, and exports 200-DPI diagnostic plots.

Author: Julián E. De La Cruz Charles (@Blkphxenix)
Track: 11 — Applied Machine Learning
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
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from generate_dataset import generate_predictive_maintenance_dataset


BASE_DIR = Path(__file__).parent
DATA_PATH = BASE_DIR / "data" / "industrial_asset_telemetry_2026.csv"
OUTPUT_DIR = BASE_DIR / "output"
PLOTS_DIR = BASE_DIR / "plots"

PLANNED_PM_COST_USD = 420.0

NUMERIC_FEATURES = [
    "operating_hours_since_pm",
    "shift_load_pct",
    "vibration_rms_mms",
    "spindle_temp_c",
    "motor_current_amp",
    "oil_pressure_bar",
    "ambient_humidity_pct",
    "alarm_count_7d",
    "thermal_wear_index",
]
CATEGORICAL_FEATURES = ["asset_class", "pm_tier"]


def ensure_dataset(csv_path: Path = DATA_PATH) -> pd.DataFrame:
    """Load the deterministic telemetry dataset, generating it first if absent."""
    if not csv_path.exists():
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        df = generate_predictive_maintenance_dataset()
        df.to_csv(csv_path, index=False)
    else:
        df = pd.read_csv(csv_path)

    required_cols = {
        "cycle_id",
        "asset_id",
        "inspection_month",
        "plant_line",
        "asset_class",
        "pm_tier",
        "operating_hours_since_pm",
        "shift_load_pct",
        "vibration_rms_mms",
        "spindle_temp_c",
        "motor_current_amp",
        "oil_pressure_bar",
        "ambient_humidity_pct",
        "alarm_count_7d",
        "unplanned_downtime_cost_usd",
        "failure_within_7d",
    }
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    df = df.sort_values("cycle_id").reset_index(drop=True)
    # Composite mechanical stress indicator combining thermal load and vibration
    df["thermal_wear_index"] = (
        (df["spindle_temp_c"] / 70.0) * (df["vibration_rms_mms"] / 4.5)
    ).round(4)
    return df


def split_deterministic(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Create deterministic 80/20 evaluation split (every 5th cycle assigned to test)."""
    test_mask = np.arange(len(df)) % 5 == 4
    return df.loc[~test_mask].copy(), df.loc[test_mask].copy()


def build_preprocessor() -> ColumnTransformer:
    """Construct preprocessing transformer for numerical and categorical predictors."""
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            (
                "cat",
                OneHotEncoder(drop="first", handle_unknown="ignore"),
                CATEGORICAL_FEATURES,
            ),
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
            n_estimators=180, learning_rate=0.05, max_depth=3, random_state=42
        ),
    }
    return {
        name: Pipeline(steps=[("prep", build_preprocessor()), ("clf", estimator)])
        for name, estimator in specs.items()
    }


def evaluate_maintenance_economics(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    downtime_costs: np.ndarray,
    thresholds: tuple[float, ...] = (0.50, 0.35, 0.25, 0.15, 0.10),
) -> pd.DataFrame:
    """
    Evaluate classification metrics and total maintenance + downtime cost across cutoffs.

    Cost model:
    - Predicted failure (TP or FP): dispatches planned PM ($420/cycle), preventing breakdown.
    - Missed failure (FN): incurs unplanned breakdown cost (`downtime_costs`).
    - True negative (TN): $0 cost.
    """
    run_to_failure_cost = float(downtime_costs[y_true == 1].sum())
    rows: list[dict[str, float | int]] = []

    for threshold in thresholds:
        y_pred = (y_prob >= threshold).astype(int)
        tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()

        pm_dispatch_cost = float((tp + fp) * PLANNED_PM_COST_USD)
        missed_breakdown_cost = float(downtime_costs[(y_pred == 0) & (y_true == 1)].sum())
        total_cost = pm_dispatch_cost + missed_breakdown_cost
        savings_vs_rtf = run_to_failure_cost - total_cost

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
                "pm_dispatch_usd": round(pm_dispatch_cost, 2),
                "missed_breakdown_usd": round(missed_breakdown_cost, 2),
                "total_cost_usd": round(total_cost, 2),
                "net_savings_vs_rtf_usd": round(savings_vs_rtf, 2),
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


def compute_portfolio_segments(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize failure incidence and breakdown exposure across operational segments."""
    df = df.copy()
    df["wear_band"] = pd.cut(
        df["operating_hours_since_pm"],
        bins=[0, 250, 450, 650, 1200],
        labels=["0-250h", "251-450h", "451-650h", "651h+"],
    )

    records: list[dict[str, str | int | float]] = []
    for label, mask in [
        ("Total_Fleet", np.ones(len(df), dtype=bool)),
        ("Tier_Condition_Based", df["pm_tier"] == "Condition_Based"),
        ("Tier_Scheduled_Standard", df["pm_tier"] == "Scheduled_Standard"),
        ("Tier_Reactive_Deferred", df["pm_tier"] == "Reactive_Deferred"),
        ("Wear_0_250h", df["wear_band"] == "0-250h"),
        ("Wear_251_450h", df["wear_band"] == "251-450h"),
        ("Wear_451_650h", df["wear_band"] == "451-650h"),
        ("Wear_651h_plus", df["wear_band"] == "651h+"),
        ("Alarms_0", df["alarm_count_7d"] == 0),
        ("Alarms_1_2", df["alarm_count_7d"].isin([1, 2])),
        ("Alarms_3_plus", df["alarm_count_7d"] >= 3),
        ("Vib_under_5_5", df["vibration_rms_mms"] < 5.5),
        ("Vib_5_5_plus", df["vibration_rms_mms"] >= 5.5),
    ]:
        sub = df.loc[mask]
        failures = int(sub["failure_within_7d"].sum())
        rate = float(sub["failure_within_7d"].mean())
        exposure = float(sub.loc[sub["failure_within_7d"] == 1, "unplanned_downtime_cost_usd"].sum())
        records.append(
            {
                "segment": label,
                "cycles_n": int(len(sub)),
                "failures_n": failures,
                "failure_rate_pct": round(rate * 100.0, 2),
                "breakdown_exposure_usd": round(exposure, 2),
            }
        )
    return pd.DataFrame(records)


def generate_plots(
    df: pd.DataFrame,
    y_test: np.ndarray,
    test_downtime_costs: np.ndarray,
    model_probs: dict[str, np.ndarray],
    drivers_df: pd.DataFrame,
    optimal_threshold: float,
    plots_dir: Path = PLOTS_DIR,
) -> None:
    """Export two 200-DPI two-panel diagnostic PNG charts."""
    plots_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.sans-serif": "DejaVu Sans", "axes.edgecolor": "#CBD5E1"})

    # Plot 1: ROC Curves & Maintenance Cost Optimization across Cutoffs
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.6), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")

    palette = {
        "LogisticRegression": ("#DC2626", 2.4),
        "GradientBoostingClassifier": ("#0F172A", 1.9),
        "RandomForestClassifier": ("#64748B", 1.8),
    }
    for name, probs in model_probs.items():
        fpr, tpr, _ = roc_curve(y_test, probs)
        auc_val = roc_auc_score(y_test, probs)
        color, lw = palette.get(name, ("#334155", 1.8))
        ax1.plot(fpr, tpr, color=color, linewidth=lw, label=f"{name} (AUC = {auc_val:.4f})")

    ax1.plot([0, 1], [0, 1], linestyle="--", color="#94A3B8", linewidth=1.1)
    ax1.set_title("Curvas ROC en Test Holdout (n = 170)", fontsize=10.8, fontweight="bold", pad=10)
    ax1.set_xlabel("False Positive Rate (1 - Especificidad)")
    ax1.set_ylabel("True Positive Rate (Recall)")
    ax1.grid(True, linestyle="--", alpha=0.45, color="#CBD5E1")
    ax1.spines[["top", "right"]].set_visible(False)
    ax1.legend(frameon=False, fontsize=8.2, loc="lower right")

    grid_t = (0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50, 0.60)
    curve_df = evaluate_maintenance_economics(
        y_test, model_probs["LogisticRegression"], test_downtime_costs, thresholds=grid_t
    )
    rtf_cost_k = float(test_downtime_costs[y_test == 1].sum()) / 1000.0
    opt_cost_k = float(
        curve_df.loc[curve_df["threshold"] == optimal_threshold, "total_cost_usd"].iloc[0]
    ) / 1000.0
    std_cost_k = float(
        curve_df.loc[curve_df["threshold"] == 0.50, "total_cost_usd"].iloc[0]
    ) / 1000.0

    ax2.plot(
        curve_df["threshold"],
        curve_df["total_cost_usd"] / 1000.0,
        color="#0F172A",
        marker="o",
        markersize=4.8,
        linewidth=2.2,
        label="Costo Total ML ($k)",
    )
    ax2.axhline(
        rtf_cost_k,
        color="#94A3B8",
        linestyle="-.",
        linewidth=1.4,
        label=f"Sin Mantenimiento Preventivo (${rtf_cost_k:.1f}k)",
    )
    ax2.axvline(
        optimal_threshold,
        color="#DC2626",
        linestyle="--",
        linewidth=1.6,
        label=f"Óptimo t={optimal_threshold:.2f} (${opt_cost_k:.1f}k)",
    )
    ax2.axvline(
        0.50,
        color="#334155",
        linestyle=":",
        linewidth=1.5,
        label=f"Estándar t=0.50 (${std_cost_k:.1f}k)",
    )
    ax2.annotate(
        f"${opt_cost_k:.1f}k",
        xy=(optimal_threshold, opt_cost_k),
        xytext=(optimal_threshold + 0.015, opt_cost_k + 16.0),
        fontsize=8.5,
        fontweight="bold",
        color="#DC2626",
    )
    ax2.annotate(
        f"${std_cost_k:.1f}k",
        xy=(0.50, std_cost_k),
        xytext=(0.43, std_cost_k + 14.0),
        fontsize=8.5,
        fontweight="bold",
        color="#334155",
    )
    ax2.set_title(
        "Optimización de Umbral: Costo PM (USD 420) vs. Paro (USD 4.9k)",
        fontsize=10.5,
        fontweight="bold",
        pad=10,
    )
    ax2.set_xlabel("Umbral de Probabilidad de Falla (P >= t)")
    ax2.set_ylabel("Costo Total Simulado (miles USD)")
    ax2.set_ylim(30, 320)
    ax2.grid(True, linestyle="--", alpha=0.45, color="#CBD5E1")
    ax2.spines[["top", "right"]].set_visible(False)
    ax2.legend(frameon=False, fontsize=8.0, loc="center left")

    fig.tight_layout()
    fig.savefig(
        plots_dir / "01_roc_and_maintenance_cost_optimization.png",
        dpi=200,
        bbox_inches="tight",
    )
    plt.close(fig)

    # Plot 2: Standardized Feature Drivers & Failure Risk by Wear/Alarm Segments
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.6), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")

    top_drv = drivers_df.head(8).iloc[::-1]
    clean_names = [
        f.replace("num__", "")
        .replace("cat__pm_tier_", "tier:")
        .replace("cat__asset_class_", "asset:")
        for f in top_drv["feature"]
    ]
    d_colors = ["#DC2626" if b > 0 else "#0F172A" for b in top_drv["beta_log_odds"]]
    hbars = ax1.barh(clean_names, top_drv["beta_log_odds"], color=d_colors, height=0.62)
    ax1.axvline(0, color="#475569", linewidth=1.0)
    ax1.set_title(
        "Impulsores Estandarizados de Falla (Log-Odds β)",
        fontsize=10.5,
        fontweight="bold",
        pad=10,
    )
    ax1.set_xlabel("Coeficiente Estandarizado (β)")
    ax1.set_xlim(
        min(top_drv["beta_log_odds"]) * 1.32, max(top_drv["beta_log_odds"]) * 1.28
    )
    ax1.grid(axis="x", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax1.spines[["top", "right"]].set_visible(False)
    for bar, val in zip(hbars, top_drv["beta_log_odds"]):
        offset = 0.035 if val >= 0 else -0.035
        ha = "left" if val >= 0 else "right"
        ax1.text(
            val + offset,
            bar.get_y() + bar.get_height() / 2,
            f"{val:+.2f}",
            va="center",
            ha=ha,
            fontsize=8.2,
            fontweight="bold",
            color="#0F172A",
        )

    df_plot = df.copy()
    df_plot["wear_band"] = pd.cut(
        df_plot["operating_hours_since_pm"],
        bins=[0, 250, 450, 650, 1200],
        labels=["0-250h", "251-450h", "451-650h", "651h+"],
    )
    wear_stats = (
        df_plot.groupby("wear_band", observed=False)["failure_within_7d"]
        .agg(["count", "mean"])
        .reset_index()
    )
    wear_stats["rate_pct"] = wear_stats["mean"] * 100.0
    bar_colors = ["#334155", "#334155", "#0F172A", "#DC2626"]
    vbars = ax2.bar(
        wear_stats["wear_band"].astype(str),
        wear_stats["rate_pct"],
        color=bar_colors,
        width=0.56,
    )
    ax2.set_title(
        "Tasa de Falla a 7 Días por Horas desde Último PM (n = 850)",
        fontsize=10.5,
        fontweight="bold",
        pad=10,
    )
    ax2.set_xlabel("Horas Operativas Acumuladas desde PM")
    ax2.set_ylabel("Tasa de Falla Simulada (%)")
    ax2.set_ylim(0, max(wear_stats["rate_pct"]) * 1.24)
    ax2.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax2.spines[["top", "right"]].set_visible(False)
    for bar, (_, row) in zip(vbars, wear_stats.iterrows()):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.0,
            f"{row['rate_pct']:.1f}%\n(n={int(row['count'])})",
            ha="center",
            va="bottom",
            fontsize=8.2,
            fontweight="bold",
            color="#0F172A",
        )

    fig.tight_layout()
    fig.savefig(
        plots_dir / "02_feature_drivers_and_asset_risk_tiers.png",
        dpi=200,
        bbox_inches="tight",
    )
    plt.close(fig)


def run_pipeline() -> None:
    """Execute end-to-end training, evaluation, export, and diagnostic visualization."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    df = ensure_dataset()

    train_df, test_df = split_deterministic(df)
    feature_cols = NUMERIC_FEATURES + CATEGORICAL_FEATURES
    X_train, y_train = train_df[feature_cols], train_df["failure_within_7d"].to_numpy()
    X_test, y_test = test_df[feature_cols], test_df["failure_within_7d"].to_numpy()
    test_costs = test_df["unplanned_downtime_cost_usd"].to_numpy()

    models = build_models()
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    benchmark_rows: list[dict[str, float | str]] = []
    model_probs: dict[str, np.ndarray] = {}

    for name, pipe in models.items():
        cv_auc = cross_val_score(pipe, X_train, y_train, cv=cv, scoring="roc_auc").mean()
        pipe.fit(X_train, y_train)
        probs = pipe.predict_proba(X_test)[:, 1]
        model_probs[name] = probs

        benchmark_rows.append(
            {
                "model": name,
                "cv5_roc_auc": round(float(cv_auc), 4),
                "test_roc_auc": round(float(roc_auc_score(y_test, probs)), 4),
                "test_pr_auc": round(float(average_precision_score(y_test, probs)), 4),
                "brier_score": round(float(brier_score_loss(y_test, probs)), 4),
            }
        )

    benchmark_df = pd.DataFrame(benchmark_rows).sort_values(
        "test_roc_auc", ascending=False
    )

    # Shop-floor legacy rule baseline: spindle_temp >= 80C OR vibration >= 6.2 mm/s
    legacy_pred = (
        (test_df["spindle_temp_c"] >= 80.0) | (test_df["vibration_rms_mms"] >= 6.2)
    ).astype(int).to_numpy()
    tn_l, fp_l, fn_l, tp_l = confusion_matrix(y_test, legacy_pred).ravel()
    legacy_cost = float((tp_l + fp_l) * PLANNED_PM_COST_USD) + float(
        test_costs[(legacy_pred == 0) & (y_test == 1)].sum()
    )

    econ_df = evaluate_maintenance_economics(
        y_test,
        model_probs["LogisticRegression"],
        test_costs,
        thresholds=(0.50, 0.35, 0.25, 0.15, 0.10),
    )
    optimal_row = econ_df.loc[econ_df["total_cost_usd"].idxmin()]
    optimal_threshold = float(optimal_row["threshold"])

    drivers_df = extract_logistic_drivers(models["LogisticRegression"])
    segments_df = compute_portfolio_segments(df)

    benchmark_df.to_csv(OUTPUT_DIR / "model_benchmark.csv", index=False)
    econ_df.to_csv(OUTPUT_DIR / "threshold_economics.csv", index=False)
    drivers_df.to_csv(OUTPUT_DIR / "logistic_feature_drivers.csv", index=False)
    segments_df.to_csv(OUTPUT_DIR / "fleet_risk_segments.csv", index=False)

    generate_plots(
        df=df,
        y_test=y_test,
        test_downtime_costs=test_costs,
        model_probs=model_probs,
        drivers_df=drivers_df,
        optimal_threshold=optimal_threshold,
    )

    rtf_cost = float(test_costs[y_test == 1].sum())
    std_cost = float(econ_df.loc[econ_df["threshold"] == 0.50, "total_cost_usd"].iloc[0])
    opt_cost = float(optimal_row["total_cost_usd"])
    cost_drop_vs_std = (std_cost - opt_cost) / std_cost * 100.0
    cost_drop_vs_rtf = (rtf_cost - opt_cost) / rtf_cost * 100.0

    print("=== FLEET TELEMETRY SUMMARY (SIMULATED SCENARIO) ===")
    print(f"Total cycles: {len(df)} | Train: {len(train_df)} | Test: {len(test_df)}")
    print(
        f"Overall 7d failures: {int(df['failure_within_7d'].sum())} ({df['failure_within_7d'].mean():.2%}) | "
        f"Total breakdown exposure: ${df.loc[df['failure_within_7d']==1, 'unplanned_downtime_cost_usd'].sum():,.2f}"
    )
    print(
        f"Test 7d failures: {int(y_test.sum())} ({y_test.mean():.2%}) | "
        f"Run-to-Failure cost: ${rtf_cost:,.2f}"
    )
    print("\n=== FLEET SEGMENTS ===")
    print(segments_df.to_string(index=False))
    print("\n=== MODEL BENCHMARK (TEST HOLDOUT n=170) ===")
    print(benchmark_df.to_string(index=False))
    print(
        f"\nLegacy Rule (temp>=80C OR vib>=6.2): TP={tp_l}, FP={fp_l}, TN={tn_l}, FN={fn_l} | "
        f"Precision={precision_score(y_test, legacy_pred):.4f}, Recall={recall_score(y_test, legacy_pred):.4f}, "
        f"F1={f1_score(y_test, legacy_pred):.4f} | Total Cost=${legacy_cost:,.2f}"
    )
    print("\n=== LOGISTIC REGRESSION THRESHOLD ECONOMICS ===")
    print(econ_df.to_string(index=False))
    print(
        f"\nOptimal threshold t={optimal_threshold:.2f} -> Total Cost=${opt_cost:,.2f} "
        f"(-{cost_drop_vs_std:.2f}% vs t=0.50 [${std_cost:,.2f}], -{cost_drop_vs_rtf:.2f}% vs Run-to-Failure [${rtf_cost:,.2f}])"
    )
    print("\n=== STANDARDIZED FEATURE DRIVERS ===")
    print(drivers_df.to_string(index=False))


if __name__ == "__main__":
    run_pipeline()
