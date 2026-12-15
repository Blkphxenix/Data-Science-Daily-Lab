"""
E-Commerce Order & Payment Reconciliation ETL & Data Quality Pipeline.

Author: Julián E. De La Cruz Charles (@Blkphxenix)
Track: 02 — Automated ETL & Data Quality Pipeline
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import re
import pandas as pd


BASE_DIR = Path(__file__).parent
RAW_DATA_PATH = BASE_DIR / "data" / "raw_ecommerce_orders_2026.csv"
OUTPUT_DIR = BASE_DIR / "output"

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ISO_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DATE_FORMATS = ("%Y-%m-%d", "%m/%d/%Y", "%Y/%m/%d")

COUNTRY_MAP = {
    "mx": "MX",
    "mexico": "MX",
    "méxico": "MX",
    "us": "US",
    "usa": "US",
    "united states": "US",
    "co": "CO",
    "colombia": "CO",
    "ar": "AR",
    "argentina": "AR",
    "cl": "CL",
    "chile": "CL",
}

CHANNEL_MAP = {
    "web": "Web",
    "mobile app": "Mobile App",
    "app": "Mobile App",
    "marketplace": "Marketplace",
    "mkt": "Marketplace",
}

STATUS_MAP = {
    "delivered": "Delivered",
    "shipped": "Shipped",
    "processing": "Processing",
    "cancelled": "Cancelled",
    "refunded": "Refunded",
}

REQUIRED_COLUMNS = {
    "order_id",
    "order_date",
    "customer_email",
    "country",
    "channel",
    "payment_method",
    "gross_amount_usd",
    "discount_usd",
    "shipping_days",
    "order_status",
}


def load_raw_orders(csv_path: Path = RAW_DATA_PATH) -> pd.DataFrame:
    """Load raw transactional orders preserving original strings for quality profiling."""
    df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing required schema columns: {sorted(missing)}")
    return df


def parse_float_currency(raw_value: str) -> float | None:
    """Parse currency-formatted string into float, returning None if empty or unparseable."""
    cleaned = raw_value.strip().replace("$", "").replace(",", "")
    if not cleaned:
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None


def parse_order_date(raw_value: str) -> tuple[str | None, bool]:
    """Parse heterogeneous date formats into canonical YYYY-MM-DD."""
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


def deduplicate_orders(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Trim order_id keys and remove duplicate records keeping first occurrence."""
    deduped = df.copy()
    deduped["order_id_clean"] = deduped["order_id"].str.strip()
    before_count = len(deduped)
    deduped = deduped.drop_duplicates(subset=["order_id_clean"], keep="first").reset_index(drop=True)
    duplicates_removed = before_count - len(deduped)
    return deduped, duplicates_removed


def compute_country_shipping_medians(df: pd.DataFrame) -> dict[str, int]:
    """Compute valid (0-60 days) median shipping_days per normalized country."""
    medians: dict[str, int] = {}
    country_norm = df["country"].str.strip().str.lower().map(COUNTRY_MAP).fillna("UNKNOWN")
    shipping_num = pd.to_numeric(df["shipping_days"].str.strip(), errors="coerce")
    valid_mask = shipping_num.between(0, 60) & country_norm.ne("UNKNOWN")

    grouped = shipping_num[valid_mask].groupby(country_norm[valid_mask]).median()
    for country_code, median_val in grouped.items():
        medians[str(country_code)] = int(round(float(median_val)))
    return medians


def compute_tukey_upper_fence(df: pd.DataFrame) -> float:
    """Compute 3x IQR extreme upper fence over positive parsed gross amounts."""
    parsed = df["gross_amount_usd"].apply(parse_float_currency)
    positive_gross = parsed[parsed.notna() & (parsed > 0)].astype(float)
    q1 = float(positive_gross.quantile(0.25))
    q3 = float(positive_gross.quantile(0.75))
    return q3 + 3.0 * (q3 - q1)


def sanitize_and_partition(
    deduped_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int], dict[str, int], float]:
    """Apply normalization, imputation, and quarantine rules across deduplicated orders."""
    country_medians = compute_country_shipping_medians(deduped_df)
    upper_fence = compute_tukey_upper_fence(deduped_df)

    repair_counts: dict[str, int] = {
        "dates_reformatted": 0,
        "emails_trimmed_lowercased": 0,
        "countries_normalized": 0,
        "channels_imputed": 0,
        "channels_normalized": 0,
        "currency_stripped": 0,
        "discounts_imputed": 0,
        "shipping_imputed": 0,
        "statuses_normalized": 0,
    }
    reason_counts: dict[str, int] = {}
    clean_records: list[dict[str, object]] = []
    quarantine_records: list[dict[str, object]] = []

    for row in deduped_df.itertuples(index=False):
        reasons: list[str] = []

        iso_date, date_reformatted = parse_order_date(row.order_date)
        if iso_date is None:
            reasons.append("invalid_or_missing_date")
        elif date_reformatted:
            repair_counts["dates_reformatted"] += 1

        email_clean = row.customer_email.strip().lower()
        if not email_clean or not EMAIL_PATTERN.match(email_clean):
            reasons.append("invalid_or_missing_email")
        elif row.customer_email != email_clean:
            repair_counts["emails_trimmed_lowercased"] += 1

        country_norm = COUNTRY_MAP.get(row.country.strip().lower(), "UNKNOWN")
        if row.country != country_norm:
            repair_counts["countries_normalized"] += 1
        if country_norm == "UNKNOWN":
            reasons.append("unknown_country")

        ch_key = row.channel.strip().lower()
        if not ch_key:
            channel_norm = "Web"
            repair_counts["channels_imputed"] += 1
        else:
            channel_norm = CHANNEL_MAP.get(ch_key, "Web")
            if row.channel != channel_norm:
                repair_counts["channels_normalized"] += 1

        if "$" in row.gross_amount_usd or "," in row.gross_amount_usd:
            repair_counts["currency_stripped"] += 1
        gross_val = parse_float_currency(row.gross_amount_usd)
        if gross_val is None:
            reasons.append("missing_gross_amount")
        elif gross_val <= 0:
            reasons.append("non_positive_gross_amount")
        elif gross_val > upper_fence:
            reasons.append("extreme_gross_outlier")

        disc_raw = row.discount_usd.strip()
        if not disc_raw:
            disc_val: float | None = 0.0
            repair_counts["discounts_imputed"] += 1
        else:
            disc_val = parse_float_currency(disc_raw)
            if disc_val is None:
                reasons.append("invalid_discount")
            elif disc_val < 0:
                reasons.append("negative_discount")
            elif gross_val is not None and gross_val > 0 and disc_val > gross_val:
                reasons.append("discount_exceeds_gross")

        ship_raw = row.shipping_days.strip()
        if not ship_raw:
            ship_val: int | None = country_medians.get(country_norm, 4)
            repair_counts["shipping_imputed"] += 1
        else:
            try:
                ship_val = int(ship_raw)
                if ship_val < 0 or ship_val > 60:
                    reasons.append("invalid_shipping_days")
            except ValueError:
                ship_val = None
                reasons.append("invalid_shipping_days")

        status_norm = STATUS_MAP.get(row.order_status.strip().lower(), "Processing")
        if row.order_status != status_norm:
            repair_counts["statuses_normalized"] += 1

        if reasons:
            for reason in reasons:
                reason_counts[reason] = reason_counts.get(reason, 0) + 1
            quarantine_records.append(
                {
                    "order_id": row.order_id_clean,
                    "order_date_raw": row.order_date,
                    "country_raw": row.country,
                    "gross_amount_raw": row.gross_amount_usd,
                    "discount_raw": row.discount_usd,
                    "shipping_days_raw": row.shipping_days,
                    "quarantine_reasons": ";".join(reasons),
                }
            )
        else:
            assert gross_val is not None and disc_val is not None and ship_val is not None
            net_val = round(gross_val - disc_val, 2)
            discount_rate = round(100.0 * disc_val / gross_val, 2)
            clean_records.append(
                {
                    "order_id": row.order_id_clean,
                    "order_date": iso_date,
                    "customer_email": email_clean,
                    "country": country_norm,
                    "channel": channel_norm,
                    "payment_method": row.payment_method.strip(),
                    "gross_amount_usd": round(gross_val, 2),
                    "discount_usd": round(disc_val, 2),
                    "net_amount_usd": net_val,
                    "discount_rate_pct": discount_rate,
                    "shipping_days": ship_val,
                    "order_status": status_norm,
                }
            )

    return (
        pd.DataFrame(clean_records),
        pd.DataFrame(quarantine_records),
        repair_counts,
        reason_counts,
        round(upper_fence, 2),
    )


def main() -> None:
    """Execute the end-to-end Bronze-to-Silver ETL pipeline and print quality audit."""
    raw_df = load_raw_orders()
    deduped_df, duplicates_removed = deduplicate_orders(raw_df)
    clean_df, quarantine_df, repairs, reasons, upper_fence = sanitize_and_partition(deduped_df)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    clean_df.to_csv(OUTPUT_DIR / "clean_orders_2026.csv", index=False)
    quarantine_df.to_csv(OUTPUT_DIR / "quarantine_orders_2026.csv", index=False)

    print("=== ETL & DATA QUALITY AUDIT ===")
    print(f"  raw_rows: {len(raw_df)}")
    print(f"  duplicates_removed: {duplicates_removed}")
    print(f"  unique_orders_evaluated: {len(deduped_df)}")
    print(f"  silver_clean_rows: {len(clean_df)}")
    print(f"  quarantined_rows: {len(quarantine_df)}")
    print(f"  tukey_3x_iqr_upper_fence_usd: {upper_fence:.2f}")

    print("\n=== FORMAT & IMPUTATION REPAIRS ===")
    for key, count in sorted(repairs.items()):
        print(f"  {key}: {count}")

    print("\n=== QUARANTINE REASONS ===")
    for reason, count in sorted(reasons.items(), key=lambda item: item[1], reverse=True):
        print(f"  {reason}: {count}")

    print("\n=== SILVER FINANCIAL RECONCILIATION ===")
    print(f"  gross_revenue_usd: {clean_df['gross_amount_usd'].sum():,.2f}")
    print(f"  discount_total_usd: {clean_df['discount_usd'].sum():,.2f}")
    print(f"  net_revenue_usd: {clean_df['net_amount_usd'].sum():,.2f}")
    print(f"  avg_net_ticket_usd: {clean_df['net_amount_usd'].mean():.2f}")
    print(f"  avg_shipping_days: {clean_df['shipping_days'].mean():.2f}")

    print("\n=== SILVER METRICS BY COUNTRY ===")
    country_summary = (
        clean_df.groupby("country")
        .agg(
            orders=("order_id", "count"),
            net_revenue_usd=("net_amount_usd", lambda s: round(s.sum(), 2)),
            avg_shipping_days=("shipping_days", lambda s: round(s.mean(), 2)),
        )
        .sort_values("orders", ascending=False)
    )
    print(country_summary.to_string())


if __name__ == "__main__":
    main()
