"""
FinTech Credit Default Risk Scoring & Threshold Optimization ML Pipeline.

Author: Julián E. De La Cruz Charles (@Blkphxenix)
Track: 05 — Applied Machine Learning
"""

from __future__ import annotations

from pathlib import Path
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
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


DATA_PATH = Path(__file__).parent / "data" / "fintech_loan_applications_2026.csv"
OUTPUT_DIR = Path(__file__).parent / "output"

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

    for name, pipe in pipelines.items():
        pipe.fit(x_train, y_train)
        probs = pipe.predict_proba(x_test)[:, 1]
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

    print("=== MODEL COMPARISON (80/20 TEST SPLIT) ===")
    print(comparison_df.to_string(index=False))
    print("\n=== LOGISTIC REGRESSION THRESHOLD ECONOMICS ===")
    print(threshold_df.to_string(index=False))
    print("\n=== TOP STANDARDIZED RISK DRIVERS ===")
    print(drivers_df.to_string(index=False))


if __name__ == "__main__":
    main()
