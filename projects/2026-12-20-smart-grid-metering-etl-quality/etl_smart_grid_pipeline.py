"""
Smart-Grid Commercial Energy Metering & Tariff Billing ETL Pipeline.

Author: Julián E. De La Cruz Charles (@Blkphxenix)
Track: 08 — Automated ETL & Data Quality Pipeline
"""

from __future__ import annotations

import csv
from datetime import date, datetime, timedelta
from pathlib import Path
import random
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


BASE_DIR = Path(__file__).parent
RAW_DATA_PATH = BASE_DIR / "data" / "raw_smart_meter_readings_2026.csv"
OUTPUT_DIR = BASE_DIR / "output"
PLOTS_DIR = BASE_DIR / "plots"

METER_PATTERN = re.compile(r"^MTR-\d{5}$")
ISO_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DATE_FORMATS = ("%Y-%m-%d", "%m/%d/%Y", "%Y/%m/%d")

REGION_MAP = {
    "north": "North",
    "norte": "North",
    "nte": "North",
    "center": "Center",
    "centro": "Center",
    "ctr": "Center",
    "south": "South",
    "sur": "South",
    "east": "East",
    "este": "East",
    "est": "East",
}

TIER_MAP = {
    "industrial": "Industrial",
    "ind": "Industrial",
    "commercial": "Commercial",
    "comercial": "Commercial",
    "com": "Commercial",
    "municipal": "Municipal",
    "muni": "Municipal",
}

STATUS_MAP = {
    "synced": "Synced",
    "ok": "Synced",
    "active": "Synced",
    "warning": "Warning",
    "warn": "Warning",
    "delayed": "Delayed",
    "late": "Delayed",
}

REQUIRED_COLUMNS = {
    "reading_id",
    "reading_date",
    "meter_code",
    "grid_region",
    "customer_tier",
    "kwh_consumed",
    "gross_charge_usd",
    "credit_usd",
    "power_factor",
    "meter_status",
}


def generate_raw_meter_dataset(output_path: Path = RAW_DATA_PATH, seed: int = 20261220) -> None:
    """Synthesize a deterministic raw smart-meter CSV (840 rows) with realistic Bronze defects."""
    rng = random.Random(seed)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    region_choices = ["North", "Center", "South", "East"]
    region_weights = [0.32, 0.28, 0.22, 0.18]
    region_variants = {
        "North": ["North", "north", "Norte", "NTE", " norte "],
        "Center": ["Center", "center", "Centro", "CTR", "centro "],
        "South": ["South", "south", "Sur", " sur"],
        "East": ["East", "east", "Este", "EST"],
    }

    tier_choices = ["Commercial", "Industrial", "Municipal"]
    tier_weights = [0.48, 0.28, 0.24]
    tier_variants = {
        "Industrial": ["Industrial", "ind", "IND", "industrial"],
        "Commercial": ["Commercial", "comercial", "COM", "commercial"],
        "Municipal": ["Municipal", "muni", "MUNI", "municipal"],
    }

    status_variants = {
        "Synced": ["Synced", "ok", "OK", "active", "synced"],
        "Warning": ["Warning", "warn", "WARNING"],
        "Delayed": ["Delayed", "delayed", "late"],
    }

    tier_params = {
        "Industrial": {"kwh_mu": 4250.0, "kwh_sd": 880.0, "rate": 0.135, "pf_mu": 0.87, "pf_sd": 0.045},
        "Commercial": {"kwh_mu": 1480.0, "kwh_sd": 340.0, "rate": 0.165, "pf_mu": 0.93, "pf_sd": 0.032},
        "Municipal": {"kwh_mu": 940.0, "kwh_sd": 210.0, "rate": 0.125, "pf_mu": 0.95, "pf_sd": 0.025},
    }

    start_dt = date(2026, 7, 1)
    unique_rows: list[dict[str, str]] = []
    n_unique = 800

    # Pre-assign mutually controlled defect indices across the 800 unique rows
    indices = list(range(n_unique))
    rng.shuffle(indices)

    def take(count: int) -> set[int]:
        picked = set(indices[:count])
        del indices[:count]
        return picked

    idx_missing_kwh = take(20)
    idx_non_pos_kwh = take(14)
    idx_extreme_kwh = take(16)
    idx_bad_date = take(18)
    idx_bad_meter = take(14)
    idx_bad_region = take(10)
    idx_bad_gross = take(14)
    idx_bad_pf = take(18)
    idx_neg_credit = take(8)
    idx_excess_credit = take(9)

    # Repairable nulls (imputed in Silver)
    repair_pool = list(indices)
    rng.shuffle(repair_pool)
    idx_null_tier = set(repair_pool[:26])
    idx_null_credit = set(repair_pool[26:60])
    idx_null_pf = set(repair_pool[60:106])

    for i in range(n_unique):
        rid = f"SMR-2026-{i + 1:04d}"
        dt = start_dt + timedelta(days=rng.randint(0, 165))
        region = rng.choices(region_choices, weights=region_weights, k=1)[0]
        tier = rng.choices(tier_choices, weights=tier_weights, k=1)[0]
        params = tier_params[tier]

        meter_num = 10000 + ((i * 73 + rng.randint(1, 50)) % 89999)
        meter_str = f"MTR-{meter_num:05d}"
        if rng.random() < 0.14:
            meter_str = f" {meter_str.lower()} "

        # Date formatting noise
        r_date_fmt = rng.random()
        if i in idx_bad_date:
            date_str = rng.choice(["", "N/A", "2026-02-30", "13/45/2026"])
        elif r_date_fmt < 0.13:
            date_str = dt.strftime("%m/%d/%Y")
        elif r_date_fmt < 0.25:
            date_str = dt.strftime("%Y/%m/%d")
        else:
            date_str = dt.strftime("%Y-%m-%d")

        if i in idx_bad_meter:
            meter_str = rng.choice(["", "BAD-MTR", "MTR-XYZ", "ERR01"])

        # Region noise
        if i in idx_bad_region:
            region_str = rng.choice(["EXT", "OFFGRID", "Unknown_Zone"])
        elif rng.random() < 0.26:
            region_str = rng.choice(region_variants[region][1:])
        else:
            region_str = region

        # Tier noise & repairable nulls
        if i in idx_null_tier:
            tier_str = ""
        elif rng.random() < 0.20:
            tier_str = rng.choice(tier_variants[tier][1:])
        else:
            tier_str = tier

        # Base consumption & billing
        kwh_val = max(180.0, rng.gauss(params["kwh_mu"], params["kwh_sd"]))
        if region == "North" and tier == "Industrial":
            kwh_val *= 1.12
        rate_noise = rng.uniform(0.96, 1.04)
        gross_val = round(kwh_val * params["rate"] * rate_noise, 2)

        # Credit (solar net-metering higher in South)
        credit_prob = 0.42 if region == "South" else 0.22
        if rng.random() < credit_prob:
            credit_val = round(gross_val * rng.uniform(0.04, 0.14), 2)
        else:
            credit_val = 0.0

        pf_val = min(0.99, max(0.68, rng.gauss(params["pf_mu"], params["pf_sd"])))
        if region == "North" and tier == "Industrial" and rng.random() < 0.30:
            pf_val = round(rng.uniform(0.76, 0.84), 3)
        else:
            pf_val = round(pf_val, 3)

        # Inject kWh & financial anomalies
        if i in idx_missing_kwh:
            kwh_str = rng.choice(["", "N/A"])
        elif i in idx_non_pos_kwh:
            kwh_str = f"{rng.choice([0.0, -42.5, -185.0]):.2f}"
        elif i in idx_extreme_kwh:
            # Firmware x100 multiplier glitch
            spike_kwh = round(kwh_val * rng.uniform(22.0, 38.0), 2)
            gross_val = round(spike_kwh * params["rate"], 2)
            kwh_str = f"{spike_kwh:,.2f} kWh"
        else:
            if rng.random() < 0.16:
                kwh_str = f"{kwh_val:,.2f} kWh"
            else:
                kwh_str = f"{kwh_val:.2f}"

        if i in idx_bad_gross:
            gross_str = rng.choice(["", "N/A", "0.00", "-125.40"])
        elif rng.random() < 0.18:
            gross_str = f"${gross_val:,.2f}"
        else:
            gross_str = f"{gross_val:.2f}"

        if i in idx_null_credit:
            credit_str = ""
        elif i in idx_neg_credit:
            credit_str = f"-{rng.uniform(12.0, 85.0):.2f}"
        elif i in idx_excess_credit:
            credit_str = f"{gross_val + rng.uniform(25.0, 140.0):.2f}"
        else:
            credit_str = f"${credit_val:.2f}" if (credit_val > 0 and rng.random() < 0.15) else f"{credit_val:.2f}"

        if i in idx_null_pf:
            pf_str = ""
        elif i in idx_bad_pf:
            pf_str = f"{rng.choice([1.38, 1.19, 0.24, -0.15, 0.41]):.3f}"
        else:
            pf_str = f"{pf_val:.3f}"

        # Status
        if region == "North":
            status = rng.choices(["Synced", "Warning", "Delayed"], weights=[0.66, 0.20, 0.14], k=1)[0]
        elif region == "East":
            status = rng.choices(["Synced", "Warning", "Delayed"], weights=[0.84, 0.11, 0.05], k=1)[0]
        else:
            status = rng.choices(["Synced", "Warning", "Delayed"], weights=[0.76, 0.15, 0.09], k=1)[0]

        status_str = rng.choice(status_variants[status][1:]) if rng.random() < 0.18 else status

        unique_rows.append(
            {
                "reading_id": rid,
                "reading_date": date_str,
                "meter_code": meter_str,
                "grid_region": region_str,
                "customer_tier": tier_str,
                "kwh_consumed": kwh_str,
                "gross_charge_usd": gross_str,
                "credit_usd": credit_str,
                "power_factor": pf_str,
                "meter_status": status_str,
            }
        )

    # Inject 40 gateway retry duplicate rows (15 with leading/trailing spaces on reading_id)
    dup_samples = rng.sample(unique_rows, 40)
    all_rows = list(unique_rows)
    for k, row in enumerate(dup_samples):
        dup = dict(row)
        if k < 15:
            dup["reading_id"] = f" {dup['reading_id']} "
        all_rows.append(dup)

    rng.shuffle(all_rows)

    fieldnames = [
        "reading_id",
        "reading_date",
        "meter_code",
        "grid_region",
        "customer_tier",
        "kwh_consumed",
        "gross_charge_usd",
        "credit_usd",
        "power_factor",
        "meter_status",
    ]
    with output_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_rows)


def load_raw_readings(csv_path: Path = RAW_DATA_PATH) -> pd.DataFrame:
    """Load raw smart-meter telemetry preserving original string formats for quality profiling."""
    if not csv_path.exists():
        generate_raw_meter_dataset(csv_path)
    df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing required schema columns: {sorted(missing)}")
    return df


def parse_numeric_field(raw_value: str) -> tuple[float | None, bool]:
    """Strip unit suffixes/currency symbols and parse float; returns (value, had_formatting)."""
    stripped = raw_value.strip()
    if not stripped or stripped.upper() == "N/A":
        return None, False
    had_formatting = any(tok in stripped for tok in ("$", ",", "kwh", "KWH", "kWh"))
    cleaned = re.sub(r"(?i)\s*kwh", "", stripped).replace("$", "").replace(",", "").strip()
    if not cleaned:
        return None, had_formatting
    try:
        return float(cleaned), had_formatting
    except ValueError:
        return None, had_formatting


def parse_reading_date(raw_value: str) -> tuple[str | None, bool]:
    """Parse heterogeneous date strings into canonical ISO YYYY-MM-DD."""
    stripped = raw_value.strip()
    if not stripped or stripped.upper() == "N/A":
        return None, False
    for fmt in DATE_FORMATS:
        try:
            parsed = datetime.strptime(stripped, fmt)
            reformatted = not bool(ISO_DATE_PATTERN.match(stripped))
            return parsed.strftime("%Y-%m-%d"), reformatted
        except ValueError:
            continue
    return None, False


def compute_bronze_uncleaned_totals(raw_df: pd.DataFrame) -> tuple[float, float]:
    """Compute uncleaned Bronze sums across parseable positive gross charges and kWh."""
    gross_sum = 0.0
    kwh_sum = 0.0
    for row in raw_df.itertuples(index=False):
        g_val, _ = parse_numeric_field(row.gross_charge_usd)
        k_val, _ = parse_numeric_field(row.kwh_consumed)
        if g_val is not None and g_val > 0:
            gross_sum += g_val
        if k_val is not None and k_val > 0:
            kwh_sum += k_val
    return round(gross_sum, 2), round(kwh_sum, 2)


def deduplicate_readings(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Trim reading_id keys and remove retry duplicate records keeping first occurrence."""
    deduped = df.copy()
    deduped["reading_id_clean"] = deduped["reading_id"].str.strip()
    before_count = len(deduped)
    deduped = deduped.drop_duplicates(subset=["reading_id_clean"], keep="first").reset_index(drop=True)
    return deduped, before_count - len(deduped)


def compute_tier_pf_medians(df: pd.DataFrame) -> dict[str, float]:
    """Compute valid (0.55-1.00) median power factor per normalized customer_tier."""
    tier_norm = df["customer_tier"].str.strip().str.lower().map(TIER_MAP).fillna("Commercial")
    pf_num = pd.to_numeric(df["power_factor"].str.strip(), errors="coerce")
    valid_mask = pf_num.between(0.55, 1.00)
    grouped = pf_num[valid_mask].groupby(tier_norm[valid_mask]).median()
    return {str(k): round(float(v), 3) for k, v in grouped.items()}


def compute_kwh_upper_fence(df: pd.DataFrame) -> float:
    """Compute Tukey 3x IQR extreme upper fence over positive parsed kWh readings."""
    parsed = df["kwh_consumed"].apply(lambda v: parse_numeric_field(v)[0])
    positive = parsed[parsed.notna() & (parsed > 0)].astype(float)
    q1 = float(positive.quantile(0.25))
    q3 = float(positive.quantile(0.75))
    return q3 + 3.0 * (q3 - q1)


def sanitize_and_partition(
    deduped_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int], dict[str, int], float, float]:
    """Normalize, impute controlled nulls, and quarantine invalid or extreme meter readings."""
    tier_pf_medians = compute_tier_pf_medians(deduped_df)
    tier_mode = (
        deduped_df["customer_tier"]
        .str.strip()
        .str.lower()
        .map(TIER_MAP)
        .dropna()
        .mode()
        .iloc[0]
    )
    kwh_upper_fence = compute_kwh_upper_fence(deduped_df)

    repair_counts: dict[str, int] = {
        "dates_reformatted": 0,
        "meter_codes_standardized": 0,
        "regions_normalized": 0,
        "tiers_imputed": 0,
        "tiers_normalized": 0,
        "units_and_currency_stripped": 0,
        "credits_imputed": 0,
        "power_factor_imputed": 0,
        "statuses_normalized": 0,
    }
    reason_counts: dict[str, int] = {}
    clean_records: list[dict[str, object]] = []
    quarantine_records: list[dict[str, object]] = []
    phantom_outlier_usd = 0.0

    for row in deduped_df.itertuples(index=False):
        reasons: list[str] = []

        iso_date, date_reformatted = parse_reading_date(row.reading_date)
        if iso_date is None:
            reasons.append("invalid_or_missing_date")
        elif date_reformatted:
            repair_counts["dates_reformatted"] += 1

        meter_clean = row.meter_code.strip().upper()
        if not meter_clean or not METER_PATTERN.match(meter_clean):
            reasons.append("invalid_meter_code")
        elif row.meter_code != meter_clean:
            repair_counts["meter_codes_standardized"] += 1

        region_norm = REGION_MAP.get(row.grid_region.strip().lower(), "UNKNOWN")
        if region_norm == "UNKNOWN":
            reasons.append("unknown_grid_region")
        elif row.grid_region != region_norm:
            repair_counts["regions_normalized"] += 1

        tier_key = row.customer_tier.strip().lower()
        if not tier_key:
            tier_norm = str(tier_mode)
            repair_counts["tiers_imputed"] += 1
        else:
            tier_norm = TIER_MAP.get(tier_key, str(tier_mode))
            if row.customer_tier != tier_norm:
                repair_counts["tiers_normalized"] += 1

        kwh_val, kwh_fmt = parse_numeric_field(row.kwh_consumed)
        gross_val, gross_fmt = parse_numeric_field(row.gross_charge_usd)
        if kwh_fmt or gross_fmt:
            repair_counts["units_and_currency_stripped"] += 1

        if kwh_val is None:
            reasons.append("missing_kwh")
        elif kwh_val <= 0:
            reasons.append("non_positive_kwh")
        elif kwh_val > kwh_upper_fence:
            reasons.append("extreme_kwh_outlier")
            if gross_val is not None and gross_val > 0:
                phantom_outlier_usd += gross_val

        if gross_val is None:
            reasons.append("missing_gross_charge")
        elif gross_val <= 0:
            reasons.append("non_positive_gross_charge")

        credit_raw = row.credit_usd.strip()
        if not credit_raw:
            credit_val: float | None = 0.0
            repair_counts["credits_imputed"] += 1
        else:
            credit_val, _ = parse_numeric_field(credit_raw)
            if credit_val is None:
                reasons.append("invalid_credit")
            elif credit_val < 0:
                reasons.append("negative_credit")
            elif gross_val is not None and gross_val > 0 and credit_val > gross_val:
                reasons.append("credit_exceeds_gross")

        pf_raw = row.power_factor.strip()
        if not pf_raw:
            pf_val: float | None = tier_pf_medians.get(tier_norm, 0.93)
            repair_counts["power_factor_imputed"] += 1
        else:
            pf_val, _ = parse_numeric_field(pf_raw)
            if pf_val is None or pf_val < 0.55 or pf_val > 1.00:
                reasons.append("invalid_power_factor")

        status_norm = STATUS_MAP.get(row.meter_status.strip().lower(), "Synced")
        if row.meter_status != status_norm:
            repair_counts["statuses_normalized"] += 1

        if reasons:
            for reason in reasons:
                reason_counts[reason] = reason_counts.get(reason, 0) + 1
            quarantine_records.append(
                {
                    "reading_id": row.reading_id_clean,
                    "reading_date_raw": row.reading_date,
                    "meter_code_raw": row.meter_code,
                    "grid_region_raw": row.grid_region,
                    "kwh_consumed_raw": row.kwh_consumed,
                    "gross_charge_raw": row.gross_charge_usd,
                    "credit_raw": row.credit_usd,
                    "power_factor_raw": row.power_factor,
                    "quarantine_reasons": ";".join(reasons),
                }
            )
        else:
            assert kwh_val is not None and gross_val is not None and credit_val is not None and pf_val is not None
            net_val = round(gross_val - credit_val, 2)
            eff_tariff = round(gross_val / kwh_val, 4)
            credit_rate_pct = round(100.0 * credit_val / gross_val, 2)
            clean_records.append(
                {
                    "reading_id": row.reading_id_clean,
                    "reading_date": iso_date,
                    "meter_code": meter_clean,
                    "grid_region": region_norm,
                    "customer_tier": tier_norm,
                    "kwh_consumed": round(kwh_val, 2),
                    "gross_charge_usd": round(gross_val, 2),
                    "credit_usd": round(credit_val, 2),
                    "net_charge_usd": net_val,
                    "credit_rate_pct": credit_rate_pct,
                    "effective_tariff_usd_kwh": eff_tariff,
                    "power_factor": round(pf_val, 3),
                    "low_pf_flag": int(pf_val < 0.85),
                    "meter_status": status_norm,
                }
            )

    return (
        pd.DataFrame(clean_records),
        pd.DataFrame(quarantine_records),
        repair_counts,
        reason_counts,
        round(kwh_upper_fence, 2),
        round(phantom_outlier_usd, 2),
    )


def generate_plots(
    raw_count: int,
    deduped_count: int,
    clean_df: pd.DataFrame,
    quarantine_df: pd.DataFrame,
    reasons: dict[str, int],
    plots_dir: Path = PLOTS_DIR,
) -> None:
    """Export two 200-DPI 2-panel diagnostic figures for the Bronze->Silver ETL audit."""
    plots_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.sans-serif": "DejaVu Sans", "axes.edgecolor": "#CBD5E1"})

    # Figure 1: ETL Funnel & Quarantine Violation Pareto
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.6), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")

    stages = ["Raw Bronze", "Sin Duplicados", "Clean Silver", "Cuarentena"]
    counts = [raw_count, deduped_count, len(clean_df), len(quarantine_df)]
    colors = ["#475569", "#334155", "#0F172A", "#DC2626"]
    bars = ax1.bar(stages, counts, color=colors, width=0.54)
    ax1.set_title("Embudo ETL Bronze -> Silver (Smart-Grid)", fontsize=11, fontweight="bold", pad=10)
    ax1.set_ylabel("Registros de Telemetría")
    ax1.set_ylim(0, raw_count * 1.16)
    ax1.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax1.spines[["top", "right"]].set_visible(False)
    for bar, val in zip(bars, counts):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 14,
            f"{val:,}",
            ha="center",
            fontsize=9,
            fontweight="bold",
            color="#0F172A",
        )

    label_map = {
        "missing_kwh": "kWh nulo / N/A",
        "invalid_or_missing_date": "Fecha inválida / nula",
        "invalid_power_factor": "Factor potencia fuera rango",
        "extreme_kwh_outlier": "Outlier kWh > 3x IQR",
        "non_positive_kwh": "kWh <= 0",
        "invalid_meter_code": "Código medidor inválido",
        "missing_gross_charge": "Cargo bruto nulo",
        "non_positive_gross_charge": "Cargo bruto <= 0",
        "unknown_grid_region": "Región desconocida",
        "credit_exceeds_gross": "Crédito > cargo bruto",
        "negative_credit": "Crédito negativo",
        "invalid_credit": "Crédito inválido",
    }
    sorted_reasons = sorted(reasons.items(), key=lambda item: item[1], reverse=False)
    r_labels = [label_map.get(k, k) for k, _ in sorted_reasons]
    r_vals = [v for _, v in sorted_reasons]
    r_colors = ["#DC2626" if k == "extreme_kwh_outlier" else "#334155" for k, _ in sorted_reasons]

    hbars = ax2.barh(r_labels, r_vals, color=r_colors, height=0.62)
    ax2.set_title(f"Causas de Aislamiento en Cuarentena (n={len(quarantine_df)})", fontsize=11, fontweight="bold", pad=10)
    ax2.set_xlabel("Incidencias Detectadas")
    ax2.set_xlim(0, max(r_vals) * 1.22)
    ax2.grid(axis="x", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax2.spines[["top", "right"]].set_visible(False)
    for bar, val in zip(hbars, r_vals):
        ax2.text(
            bar.get_width() + 0.4,
            bar.get_y() + bar.get_height() / 2,
            str(val),
            va="center",
            fontsize=8.5,
            fontweight="bold",
            color="#0F172A",
        )

    fig.tight_layout()
    fig.savefig(plots_dir / "01_etl_funnel_and_quarantine_reasons.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    # Figure 2: Silver Clean Billing & Energy Consumption by Grid Region & Customer Tier
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.5), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")

    reg_sum = (
        clean_df.groupby("grid_region")
        .agg(
            readings=("reading_id", "count"),
            mwh=("kwh_consumed", lambda s: s.sum() / 1000.0),
            net_usd_k=("net_charge_usd", lambda s: s.sum() / 1000.0),
        )
        .sort_values("net_usd_k", ascending=False)
        .reset_index()
    )
    b1 = ax1.bar(reg_sum["grid_region"], reg_sum["net_usd_k"], color="#0F172A", width=0.52)
    ax1.set_title("Facturación Neta Conciliada (Silver) por Región", fontsize=11, fontweight="bold", pad=10)
    ax1.set_ylabel("Facturación Neta ($ miles USD)")
    ax1.set_ylim(0, reg_sum["net_usd_k"].max() * 1.22)
    ax1.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax1.spines[["top", "right"]].set_visible(False)
    for bar, (_, row) in zip(b1, reg_sum.iterrows()):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.5,
            f"${row['net_usd_k']:.1f}k\n({row['mwh']:.0f} MWh)",
            ha="center",
            fontsize=8.5,
            fontweight="bold",
            color="#0F172A",
        )

    tier_sum = (
        clean_df.groupby("customer_tier")
        .agg(
            readings=("reading_id", "count"),
            net_usd_k=("net_charge_usd", lambda s: s.sum() / 1000.0),
            avg_pf=("power_factor", "mean"),
        )
        .sort_values("net_usd_k", ascending=False)
        .reset_index()
    )
    tier_colors = ["#0F172A", "#334155", "#64748B"]
    b2 = ax2.bar(tier_sum["customer_tier"], tier_sum["net_usd_k"], color=tier_colors, width=0.50)
    ax2.set_title("Facturación Neta y Factor de Potencia por Segmento", fontsize=11, fontweight="bold", pad=10)
    ax2.set_ylabel("Facturación Neta ($ miles USD)")
    ax2.set_ylim(0, tier_sum["net_usd_k"].max() * 1.22)
    ax2.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
    ax2.spines[["top", "right"]].set_visible(False)
    for bar, (_, row) in zip(b2, tier_sum.iterrows()):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.8,
            f"${row['net_usd_k']:.1f}k\n(PF {row['avg_pf']:.3f})",
            ha="center",
            fontsize=8.5,
            fontweight="bold",
            color="#0F172A",
        )

    fig.tight_layout()
    fig.savefig(plots_dir / "02_silver_energy_billing_by_region_tier.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    """Execute the end-to-end Bronze-to-Silver Smart-Grid ETL pipeline and print audit metrics."""
    raw_df = load_raw_readings()
    bronze_gross_usd, bronze_kwh = compute_bronze_uncleaned_totals(raw_df)
    deduped_df, duplicates_removed = deduplicate_readings(raw_df)
    (
        clean_df,
        quarantine_df,
        repairs,
        reasons,
        kwh_upper_fence,
        phantom_outlier_usd,
    ) = sanitize_and_partition(deduped_df)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    clean_df.to_csv(OUTPUT_DIR / "clean_smart_meter_readings_2026.csv", index=False)
    quarantine_df.to_csv(OUTPUT_DIR / "quarantine_smart_meter_readings_2026.csv", index=False)
    generate_plots(len(raw_df), len(deduped_df), clean_df, quarantine_df, reasons)

    silver_gross_usd = float(clean_df["gross_charge_usd"].sum())
    silver_credit_usd = float(clean_df["credit_usd"].sum())
    silver_net_usd = float(clean_df["net_charge_usd"].sum())
    silver_kwh = float(clean_df["kwh_consumed"].sum())
    retention_pct = 100.0 * len(clean_df) / len(deduped_df)

    print("=== SMART-GRID ETL & DATA QUALITY AUDIT ===")
    print(f"  raw_rows: {len(raw_df)}")
    print(f"  duplicates_removed: {duplicates_removed}")
    print(f"  unique_readings_evaluated: {len(deduped_df)}")
    print(f"  silver_clean_rows: {len(clean_df)}")
    print(f"  quarantined_rows: {len(quarantine_df)}")
    print(f"  silver_retention_over_unique_pct: {retention_pct:.2f}")
    print(f"  tukey_3x_iqr_kwh_upper_fence: {kwh_upper_fence:.2f}")

    print("\n=== BRONZE VS SILVER RECONCILIATION ===")
    print(f"  bronze_uncleaned_gross_usd: {bronze_gross_usd:,.2f}")
    print(f"  bronze_uncleaned_kwh: {bronze_kwh:,.2f}")
    print(f"  phantom_outlier_gross_usd_isolated: {phantom_outlier_usd:,.2f}")
    print(f"  silver_gross_usd: {silver_gross_usd:,.2f}")
    print(f"  silver_credit_usd: {silver_credit_usd:,.2f}")
    print(f"  silver_net_usd: {silver_net_usd:,.2f}")
    print(f"  silver_total_kwh: {silver_kwh:,.2f}")
    print(f"  silver_avg_net_bill_usd: {clean_df['net_charge_usd'].mean():.2f}")
    print(f"  silver_avg_power_factor: {clean_df['power_factor'].mean():.3f}")
    print(f"  silver_low_pf_count_lt_085: {int(clean_df['low_pf_flag'].sum())}")

    print("\n=== FORMAT & IMPUTATION REPAIRS ===")
    for key, count in sorted(repairs.items()):
        print(f"  {key}: {count}")

    print("\n=== QUARANTINE REASONS ===")
    for reason, count in sorted(reasons.items(), key=lambda item: item[1], reverse=True):
        print(f"  {reason}: {count}")

    print("\n=== SILVER METRICS BY GRID REGION ===")
    reg_summary = (
        clean_df.groupby("grid_region")
        .agg(
            readings=("reading_id", "count"),
            mwh=("kwh_consumed", lambda s: round(s.sum() / 1000.0, 2)),
            net_usd=("net_charge_usd", lambda s: round(s.sum(), 2)),
            avg_pf=("power_factor", lambda s: round(s.mean(), 3)),
            low_pf_pct=("low_pf_flag", lambda s: round(100.0 * s.mean(), 2)),
        )
        .sort_values("net_usd", ascending=False)
    )
    print(reg_summary.to_string())

    print("\n=== SILVER METRICS BY CUSTOMER TIER ===")
    tier_summary = (
        clean_df.groupby("customer_tier")
        .agg(
            readings=("reading_id", "count"),
            mwh=("kwh_consumed", lambda s: round(s.sum() / 1000.0, 2)),
            net_usd=("net_charge_usd", lambda s: round(s.sum(), 2)),
            avg_tariff=("effective_tariff_usd_kwh", lambda s: round(s.mean(), 4)),
            avg_pf=("power_factor", lambda s: round(s.mean(), 3)),
        )
        .sort_values("net_usd", ascending=False)
    )
    print(tier_summary.to_string())


if __name__ == "__main__":
    main()
