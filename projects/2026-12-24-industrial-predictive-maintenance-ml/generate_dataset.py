"""
Deterministic Synthetic Dataset Generator for Industrial Predictive Maintenance ML.

Generates 850 synthetic asset inspection cycles across four industrial equipment classes
with realistic IIoT sensor telemetry, maintenance history, and nonlinear failure propensity.

Author: Julián E. De La Cruz Charles (@Blkphxenix)
Track: 11 — Applied Machine Learning
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd


DATA_DIR = Path(__file__).parent / "data"
OUTPUT_CSV = DATA_DIR / "industrial_asset_telemetry_2026.csv"


def generate_predictive_maintenance_dataset(
    n_rows: int = 850, seed: int = 20261224
) -> pd.DataFrame:
    """Create a deterministic synthetic IIoT predictive maintenance dataset."""
    rng = np.random.default_rng(seed)

    asset_classes = np.array(
        ["CNC_Mill", "Hydraulic_Press", "Rotary_Compressor", "Packaging_Robot"]
    )
    asset_probs = [0.30, 0.24, 0.26, 0.20]
    chosen_classes = rng.choice(asset_classes, size=n_rows, p=asset_probs)

    plant_lines = rng.choice(
        ["Line_A_Machining", "Line_B_Forming", "Line_C_Utilities", "Line_D_Packaging"],
        size=n_rows,
        p=[0.30, 0.24, 0.26, 0.20],
    )
    pm_tiers = rng.choice(
        ["Condition_Based", "Scheduled_Standard", "Reactive_Deferred"],
        size=n_rows,
        p=[0.35, 0.45, 0.20],
    )

    months = rng.choice(
        [
            "2026-07",
            "2026-08",
            "2026-09",
            "2026-10",
            "2026-11",
            "2026-12",
        ],
        size=n_rows,
        p=[0.15, 0.16, 0.17, 0.18, 0.17, 0.17],
    )

    # Operating hours since last preventive maintenance (higher under Reactive_Deferred)
    tier_pm_shift = np.where(
        pm_tiers == "Reactive_Deferred",
        210.0,
        np.where(pm_tiers == "Scheduled_Standard", 80.0, -40.0),
    )
    operating_hours_since_pm = np.clip(
        rng.normal(380.0, 145.0, size=n_rows) + tier_pm_shift, 40.0, 980.0
    ).round(1)

    shift_load_pct = np.clip(rng.normal(76.0, 12.5, size=n_rows), 38.0, 99.5).round(1)
    ambient_humidity_pct = np.clip(rng.normal(54.0, 11.0, size=n_rows), 25.0, 88.0).round(1)

    # Base telemetry influenced by asset class, load, and wear hours
    wear_factor = (operating_hours_since_pm - 350.0) / 180.0
    load_factor = (shift_load_pct - 75.0) / 15.0

    class_vib_offset = np.select(
        [
            chosen_classes == "Hydraulic_Press",
            chosen_classes == "Rotary_Compressor",
            chosen_classes == "CNC_Mill",
        ],
        [1.1, 0.7, 0.2],
        default=-0.4,
    )
    vibration_rms_mms = np.clip(
        4.1 + class_vib_offset + 0.95 * wear_factor + 0.55 * load_factor + rng.normal(0.0, 1.05, n_rows),
        1.2,
        11.8,
    ).round(2)

    class_temp_offset = np.select(
        [
            chosen_classes == "Rotary_Compressor",
            chosen_classes == "Hydraulic_Press",
            chosen_classes == "CNC_Mill",
        ],
        [5.5, 3.0, 1.5],
        default=-2.5,
    )
    spindle_temp_c = np.clip(
        68.0 + class_temp_offset + 4.4 * wear_factor + 3.2 * load_factor + rng.normal(0.0, 4.6, n_rows),
        46.0,
        104.0,
    ).round(1)

    motor_current_amp = np.clip(
        24.0 + 2.8 * load_factor + 1.4 * wear_factor + rng.normal(0.0, 2.9, n_rows),
        12.0,
        44.0,
    ).round(2)

    oil_pressure_bar = np.clip(
        6.2 - 0.55 * wear_factor + rng.normal(0.0, 0.65, n_rows),
        2.4,
        8.8,
    ).round(2)

    alarm_lambda = np.exp(
        -0.55 + 0.45 * np.maximum(wear_factor, 0.0) + 0.30 * np.maximum((vibration_rms_mms - 4.8) / 1.5, 0.0)
    )
    alarm_count_7d = np.clip(rng.poisson(alarm_lambda), 0, 9)

    # Unplanned breakdown cost depends on asset criticality
    base_cost = np.select(
        [
            chosen_classes == "Rotary_Compressor",
            chosen_classes == "Hydraulic_Press",
            chosen_classes == "CNC_Mill",
        ],
        [5900.0, 5200.0, 4600.0],
        default=3600.0,
    )
    unplanned_downtime_cost_usd = np.round(
        base_cost + rng.normal(0.0, 420.0, size=n_rows), 2
    )

    # True failure propensity (7-day breakdown probability)
    tier_logit = np.where(
        pm_tiers == "Reactive_Deferred",
        0.55,
        np.where(pm_tiers == "Condition_Based", -0.35, 0.0),
    )
    class_logit = np.select(
        [
            chosen_classes == "Hydraulic_Press",
            chosen_classes == "Rotary_Compressor",
            chosen_classes == "CNC_Mill",
        ],
        [0.25, 0.15, 0.0],
        default=-0.30,
    )

    logit = (
        -2.35
        + 0.85 * ((vibration_rms_mms - 4.6) / 1.4)
        + 0.75 * ((spindle_temp_c - 71.0) / 6.5)
        + 0.62 * ((operating_hours_since_pm - 400.0) / 160.0)
        + 0.68 * ((alarm_count_7d - 1.1) / 1.2)
        - 0.52 * ((oil_pressure_bar - 6.0) / 0.8)
        + 0.32 * ((shift_load_pct - 76.0) / 12.0)
        + 0.22 * ((motor_current_amp - 24.5) / 3.5)
        + tier_logit
        + class_logit
        + rng.normal(0.0, 0.25, size=n_rows)
    )
    failure_prob = 1.0 / (1.0 + np.exp(-logit))
    failure_within_7d = (rng.random(n_rows) < failure_prob).astype(int)

    cycle_ids = [f"CYC-{idx:04d}" for idx in range(1, n_rows + 1)]
    asset_ids = [
        f"AST-{cls[:3].upper()}-{(idx % 12) + 1:02d}"
        for idx, cls in enumerate(chosen_classes)
    ]

    df = pd.DataFrame(
        {
            "cycle_id": cycle_ids,
            "asset_id": asset_ids,
            "inspection_month": months,
            "plant_line": plant_lines,
            "asset_class": chosen_classes,
            "pm_tier": pm_tiers,
            "operating_hours_since_pm": operating_hours_since_pm,
            "shift_load_pct": shift_load_pct,
            "vibration_rms_mms": vibration_rms_mms,
            "spindle_temp_c": spindle_temp_c,
            "motor_current_amp": motor_current_amp,
            "oil_pressure_bar": oil_pressure_bar,
            "ambient_humidity_pct": ambient_humidity_pct,
            "alarm_count_7d": alarm_count_7d,
            "unplanned_downtime_cost_usd": unplanned_downtime_cost_usd,
            "failure_within_7d": failure_within_7d,
        }
    )
    return df


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    df = generate_predictive_maintenance_dataset()
    df.to_csv(OUTPUT_CSV, index=False)
    print(f"Generated {len(df)} rows -> {OUTPUT_CSV}")
    print(f"Overall 7-day failure rate: {df['failure_within_7d'].mean():.4%}")


if __name__ == "__main__":
    main()
