"""Deterministic Synthetic Dataset Generator for Hospitality SQL Analytics.

Generates 4 normalized CSV tables under ./data/ with reproducible seed 20261222:
- dim_properties.csv (5 properties)
- dim_channels.csv (5 booking channels)
- dim_guests.csv (120 corporate and leisure guest accounts)
- fact_reservations_2026.csv (720 reservation records from 2026-06-01 to 2026-11-30)
"""

from __future__ import annotations

import csv
import datetime as dt
import random
from pathlib import Path

SEED = 20261222
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"


PROPERTIES = [
    {
        "property_id": "PROP-CDX",
        "property_name": "CDMX Reforma Business",
        "property_tier": "Business",
        "region": "Central",
        "total_rooms": 180,
        "base_adr_usd": 148.00,
    },
    {
        "property_id": "PROP-CUN",
        "property_name": "Cancun Coral Resort",
        "property_tier": "Resort",
        "region": "South",
        "total_rooms": 220,
        "base_adr_usd": 218.00,
    },
    {
        "property_id": "PROP-GDL",
        "property_name": "Guadalajara Suites",
        "property_tier": "Extended_Stay",
        "region": "West",
        "total_rooms": 140,
        "base_adr_usd": 114.00,
    },
    {
        "property_id": "PROP-MTY",
        "property_name": "Monterrey Industrial Hub",
        "property_tier": "Business",
        "region": "North",
        "total_rooms": 160,
        "base_adr_usd": 136.00,
    },
    {
        "property_id": "PROP-AIR",
        "property_name": "AICM Airport Transit",
        "property_tier": "Airport_Transit",
        "region": "Central",
        "total_rooms": 150,
        "base_adr_usd": 102.00,
    },
]

CHANNELS = [
    {
        "channel_id": "CH-WEB",
        "channel_name": "Direct Web & App",
        "channel_group": "Direct",
        "commission_rate": 0.025,
        "cancel_policy": "Moderate_48h",
    },
    {
        "channel_id": "CH-CORP",
        "channel_name": "Corporate Contract",
        "channel_group": "B2B_Direct",
        "commission_rate": 0.000,
        "cancel_policy": "Contract_Flexible",
    },
    {
        "channel_id": "CH-OTA1",
        "channel_name": "Booking.com OTA",
        "channel_group": "OTA",
        "commission_rate": 0.180,
        "cancel_policy": "Free_Cancel_24h",
    },
    {
        "channel_id": "CH-OTA2",
        "channel_name": "Expedia Group OTA",
        "channel_group": "OTA",
        "commission_rate": 0.210,
        "cancel_policy": "Free_Cancel_24h",
    },
    {
        "channel_id": "CH-GDS",
        "channel_name": "Travel Agency GDS",
        "channel_group": "Agency",
        "commission_rate": 0.115,
        "cancel_policy": "Standard_72h",
    },
]

COMPANY_PREFIXES = [
    "Grupo", "Industrias", "Logística", "Consultores", "Tecnología",
    "Alimentos", "Ingeniería", "Comercial", "Servicios", "Financiera",
    "Constructora", "Sistemas", "Farmacéutica", "Energía", "Transporte",
]

COMPANY_SUFFIXES = [
    "del Norte", "Azteca", "Pacífico", "Metropolitana", "Global",
    "Andina", "Soluciones", "Continental", "Vanguardia", "Integral",
    "Horizonte", "Atlántico", "Delta", "Apex", "Nexus", "Sierra",
]

FIRST_NAMES = [
    "Alejandro", "Mariana", "Carlos", "Sofía", "Fernando", "Valeria",
    "Ricardo", "Camila", "Diego", "Elena", "Javier", "Lucía",
    "Roberto", "Paola", "Miguel", "Andrea", "Daniel", "Natalia",
]

LAST_NAMES = [
    "Mendoza", "Castillo", "Herrera", "Vargas", "Morales", "Ortega",
    "Delgado", "Ríos", "Navarro", "Salazar", "Aguilar", "Campos",
    "Paredes", "Ibarra", "Fuentes", "Rojas", "Silva", "Cárdenas",
]


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    """Write rows to UTF-8 CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def build_guests(rng: random.Random, n_guests: int = 120) -> list[dict[str, object]]:
    """Generate 120 deterministic guest/corporate accounts across 3 cohorts."""
    guests: list[dict[str, object]] = []
    cohorts = ["2026-06", "2026-07", "2026-08"]
    cohort_weights = [0.44, 0.32, 0.24]
    countries = ["MX", "US", "CA", "ES", "CO"]
    country_weights = [0.56, 0.22, 0.08, 0.07, 0.07]

    for idx in range(1, n_guests + 1):
        guest_id = f"GST-{idx:04d}"
        seg_roll = rng.random()
        if seg_roll < 0.45:
            segment = "Corporate"
            name = f"{rng.choice(COMPANY_PREFIXES)} {rng.choice(COMPANY_SUFFIXES)} #{idx:02d}"
        elif seg_roll < 0.85:
            segment = "Leisure"
            name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
        else:
            segment = "Group_Event"
            name = f"{rng.choice(COMPANY_SUFFIXES)} Events {idx:02d}"

        tier_roll = rng.random()
        if segment == "Corporate":
            tier = rng.choices(
                ["Platinum", "Gold", "Silver", "Non_Member"],
                weights=[0.28, 0.36, 0.26, 0.10],
            )[0]
        elif segment == "Group_Event":
            tier = rng.choices(
                ["Platinum", "Gold", "Silver", "Non_Member"],
                weights=[0.18, 0.32, 0.32, 0.18],
            )[0]
        else:
            tier = rng.choices(
                ["Platinum", "Gold", "Silver", "Non_Member"],
                weights=[0.08, 0.20, 0.32, 0.40],
            )[0]

        cohort = rng.choices(cohorts, weights=cohort_weights)[0]
        country = rng.choices(countries, weights=country_weights)[0]
        # Internal propensity score for repeat frequency (not exported)
        guests.append(
            {
                "guest_id": guest_id,
                "guest_name": name,
                "loyalty_tier": tier,
                "guest_segment": segment,
                "country": country,
                "cohort_month": cohort,
            }
        )
    return guests


def month_bounds(cohort_month: str) -> tuple[dt.date, dt.date]:
    """Return valid check-in date window for a guest based on cohort month."""
    year, month = map(int, cohort_month.split("-"))
    start = dt.date(year, month, 1)
    end = dt.date(2026, 11, 30)
    return start, end


def generate_reservations(
    rng: random.Random,
    guests: list[dict[str, object]],
    n_total: int = 720,
) -> list[dict[str, object]]:
    """Generate 720 reservation fact rows with realistic OTA cancellation and RFM dynamics."""
    prop_map = {p["property_id"]: p for p in PROPERTIES}
    chan_map = {c["channel_id"]: c for c in CHANNELS}

    # Assign guest activity weights so we get clear Champions / Loyal / At_Risk / Hibernating tiers
    guest_profiles: dict[str, dict[str, object]] = {}
    for g in guests:
        gid = str(g["guest_id"])
        tier = str(g["loyalty_tier"])
        seg = str(g["guest_segment"])
        if tier in {"Platinum", "Gold"} and seg == "Corporate":
            archetype = rng.choices(["high", "mid", "lapsed"], weights=[0.55, 0.30, 0.15])[0]
        elif tier in {"Platinum", "Gold"}:
            archetype = rng.choices(["high", "mid", "lapsed"], weights=[0.35, 0.45, 0.20])[0]
        else:
            archetype = rng.choices(["high", "mid", "lapsed"], weights=[0.10, 0.35, 0.55])[0]

        weight = {"high": 3.4, "mid": 1.6, "lapsed": 0.65}[archetype]
        guest_profiles[gid] = {"guest": g, "archetype": archetype, "weight": weight}

    reservations_raw: list[dict[str, object]] = []

    def create_one_reservation(gid: str, force_checked_out: bool = False, force_cohort_m0: bool = False) -> dict[str, object]:
        prof = guest_profiles[gid]
        guest = prof["guest"]
        archetype = str(prof["archetype"])
        seg = str(guest["guest_segment"])
        cohort = str(guest["cohort_month"])
        start_dt, end_dt = month_bounds(cohort)

        if force_cohort_m0:
            # First stay in cohort M0
            y, m = map(int, cohort.split("-"))
            m0_start = dt.date(y, m, 1)
            m0_end = dt.date(y, m, 28)
            checkin = m0_start + dt.timedelta(days=rng.randint(0, (m0_end - m0_start).days))
        elif archetype == "lapsed":
            # More likely earlier in their window (drives higher recency -> At_Risk / Hibernating)
            span = (end_dt - start_dt).days
            max_offset = max(10, int(span * 0.62))
            checkin = start_dt + dt.timedelta(days=rng.randint(0, max_offset))
        elif archetype == "high":
            # Active through Oct/Nov
            recent_start = max(start_dt, dt.date(2026, 8, 15))
            if rng.random() < 0.65:
                checkin = recent_start + dt.timedelta(days=rng.randint(0, (end_dt - recent_start).days))
            else:
                checkin = start_dt + dt.timedelta(days=rng.randint(0, (end_dt - start_dt).days))
        else:
            checkin = start_dt + dt.timedelta(days=rng.randint(0, (end_dt - start_dt).days))

        # Property selection conditioned on guest segment
        if seg == "Corporate":
            prop_id = rng.choices(
                ["PROP-CDX", "PROP-MTY", "PROP-GDL", "PROP-AIR", "PROP-CUN"],
                weights=[0.34, 0.28, 0.16, 0.16, 0.06],
            )[0]
        elif seg == "Group_Event":
            prop_id = rng.choices(
                ["PROP-CUN", "PROP-CDX", "PROP-GDL", "PROP-MTY", "PROP-AIR"],
                weights=[0.46, 0.22, 0.14, 0.12, 0.06],
            )[0]
        else:
            prop_id = rng.choices(
                ["PROP-CUN", "PROP-AIR", "PROP-GDL", "PROP-CDX", "PROP-MTY"],
                weights=[0.42, 0.22, 0.16, 0.12, 0.08],
            )[0]

        # Channel selection conditioned on property & archetype
        if prop_id == "PROP-CUN":
            if archetype == "high":
                chan_id = rng.choices(
                    ["CH-WEB", "CH-OTA1", "CH-OTA2", "CH-GDS", "CH-CORP"],
                    weights=[0.30, 0.32, 0.22, 0.12, 0.04],
                )[0]
            else:
                chan_id = rng.choices(
                    ["CH-OTA1", "CH-OTA2", "CH-WEB", "CH-GDS", "CH-CORP"],
                    weights=[0.38, 0.32, 0.14, 0.12, 0.04],
                )[0]
        elif seg == "Corporate":
            if archetype == "high":
                chan_id = rng.choices(
                    ["CH-CORP", "CH-WEB", "CH-GDS", "CH-OTA1", "CH-OTA2"],
                    weights=[0.46, 0.28, 0.14, 0.08, 0.04],
                )[0]
            else:
                chan_id = rng.choices(
                    ["CH-CORP", "CH-WEB", "CH-OTA1", "CH-GDS", "CH-OTA2"],
                    weights=[0.24, 0.20, 0.26, 0.16, 0.14],
                )[0]
        else:
            chan_id = rng.choices(
                ["CH-OTA1", "CH-OTA2", "CH-WEB", "CH-GDS", "CH-CORP"],
                weights=[0.32, 0.24, 0.24, 0.12, 0.08],
            )[0]

        prop = prop_map[prop_id]
        chan = chan_map[chan_id]

        # Nights and rooms
        if prop_id == "PROP-GDL":
            nights = rng.choices([3, 4, 5, 7, 10], weights=[0.20, 0.26, 0.24, 0.20, 0.10])[0]
        elif prop_id == "PROP-AIR":
            nights = rng.choices([1, 2, 3], weights=[0.62, 0.28, 0.10])[0]
        elif prop_id == "PROP-CUN":
            nights = rng.choices([2, 3, 4, 5, 6, 7], weights=[0.14, 0.24, 0.28, 0.18, 0.10, 0.06])[0]
        else:
            nights = rng.choices([1, 2, 3, 4, 5], weights=[0.22, 0.34, 0.24, 0.13, 0.07])[0]

        rooms = 1 if seg != "Group_Event" else rng.choices([1, 2, 3, 4], weights=[0.30, 0.36, 0.22, 0.12])[0]

        # Booking lead days
        if chan_id in {"CH-OTA1", "CH-OTA2"} and prop_id == "PROP-CUN":
            lead_days = rng.choices(
                [rng.randint(2, 10), rng.randint(14, 29), rng.randint(30, 75)],
                weights=[0.18, 0.34, 0.48],
            )[0]
        elif chan_id == "CH-CORP" or prop_id == "PROP-AIR":
            lead_days = rng.choices(
                [rng.randint(0, 7), rng.randint(8, 25), rng.randint(26, 45)],
                weights=[0.56, 0.34, 0.10],
            )[0]
        else:
            lead_days = rng.choices(
                [rng.randint(1, 7), rng.randint(8, 29), rng.randint(30, 65)],
                weights=[0.30, 0.44, 0.26],
            )[0]

        booking_date = checkin - dt.timedelta(days=lead_days)

        # Seasonal ADR multiplier (July-Aug peak, Oct-Nov shoulder)
        month_num = checkin.month
        season_mult = {6: 0.98, 7: 1.12, 8: 1.10, 9: 0.96, 10: 0.94, 11: 0.95}[month_num]
        if prop_id == "PROP-CUN" and month_num in {7, 8}:
            season_mult += 0.10
        chan_adr_mult = {
            "CH-WEB": 1.02,
            "CH-CORP": 0.93,
            "CH-OTA1": 1.04,
            "CH-OTA2": 1.05,
            "CH-GDS": 0.99,
        }[chan_id]
        adr_usd = round(float(prop["base_adr_usd"]) * season_mult * chan_adr_mult * rng.uniform(0.92, 1.10), 2)

        # Cancellation / No-Show probability driven by channel policy + lead time + property
        cancel_prob = {
            "CH-CORP": 0.055,
            "CH-WEB": 0.085,
            "CH-GDS": 0.130,
            "CH-OTA1": 0.240,
            "CH-OTA2": 0.285,
        }[chan_id]
        if lead_days >= 30:
            cancel_prob += 0.145
        elif lead_days >= 15:
            cancel_prob += 0.055
        if prop_id == "PROP-CUN":
            cancel_prob += 0.065
        if archetype == "lapsed":
            cancel_prob += 0.045

        if force_checked_out:
            status = "Checked_Out"
        else:
            roll = rng.random()
            if roll < cancel_prob * 0.80:
                status = "Cancelled"
            elif roll < cancel_prob:
                status = "No_Show"
            else:
                status = "Checked_Out"

        booked_gross = round(nights * rooms * adr_usd, 2)
        if status == "Checked_Out":
            realized_room = booked_gross
            ancillary_rate = {
                "PROP-CUN": rng.uniform(0.14, 0.26),
                "PROP-CDX": rng.uniform(0.08, 0.16),
                "PROP-MTY": rng.uniform(0.07, 0.14),
                "PROP-GDL": rng.uniform(0.05, 0.11),
                "PROP-AIR": rng.uniform(0.04, 0.09),
            }[prop_id]
            if chan_id in {"CH-WEB", "CH-CORP"}:
                ancillary_rate += 0.03
            ancillary = round(realized_room * ancillary_rate, 2)
            comm_cost = round(realized_room * float(chan["commission_rate"]), 2)
            net_rev = round(realized_room + ancillary - comm_cost, 2)
            lost_rev = 0.00
            cancel_flag = 0
            # Guest NPS (1-10)
            base_nps = 8.7 if chan_id in {"CH-WEB", "CH-CORP"} else 7.8
            if prop_id == "PROP-CUN":
                base_nps -= 0.4
            guest_nps: int | str = max(1, min(10, int(round(rng.gauss(base_nps, 1.1)))))
        else:
            realized_room = 0.00
            ancillary = 0.00
            comm_cost = 0.00
            net_rev = 0.00
            lost_rev = booked_gross
            cancel_flag = 1
            guest_nps = ""

        return {
            "booking_date": booking_date.isoformat(),
            "checkin_date": checkin.isoformat(),
            "guest_id": gid,
            "property_id": prop_id,
            "channel_id": chan_id,
            "nights_booked": nights,
            "rooms_count": rooms,
            "booking_lead_days": lead_days,
            "adr_usd": f"{adr_usd:.2f}",
            "booked_gross_revenue": f"{booked_gross:.2f}",
            "realized_room_revenue": f"{realized_room:.2f}",
            "ancillary_revenue": f"{ancillary:.2f}",
            "commission_cost": f"{comm_cost:.2f}",
            "net_revenue": f"{net_rev:.2f}",
            "lost_revenue": f"{lost_rev:.2f}",
            "reservation_status": status,
            "cancellation_flag": cancel_flag,
            "guest_nps": guest_nps,
        }

    # Guarantee every guest has at least 1 Checked_Out stay in M0 so RFM + M0=100% is clean
    for g in guests:
        gid = str(g["guest_id"])
        reservations_raw.append(
            create_one_reservation(gid, force_checked_out=True, force_cohort_m0=True)
        )

    # Sample remaining reservations up to n_total
    guest_ids = [str(g["guest_id"]) for g in guests]
    guest_weights = [float(guest_profiles[gid]["weight"]) for gid in guest_ids]
    remaining = n_total - len(reservations_raw)
    for _ in range(remaining):
        gid = rng.choices(guest_ids, weights=guest_weights)[0]
        reservations_raw.append(create_one_reservation(gid))

    # Sort chronologically by checkin_date and assign sequential reservation IDs
    reservations_raw.sort(key=lambda r: (str(r["checkin_date"]), str(r["booking_date"]), str(r["guest_id"])))
    final_rows: list[dict[str, object]] = []
    for idx, row in enumerate(reservations_raw, start=10001):
        ordered_row = {"reservation_id": f"RES-{idx}"}
        ordered_row.update(row)
        final_rows.append(ordered_row)

    return final_rows


def main() -> None:
    """Generate and save all normalized hospitality CSV files."""
    rng = random.Random(SEED)
    guests = build_guests(rng, n_guests=120)
    reservations = generate_reservations(rng, guests, n_total=720)

    write_csv(DATA_DIR / "dim_properties.csv", PROPERTIES)
    write_csv(DATA_DIR / "dim_channels.csv", CHANNELS)
    write_csv(DATA_DIR / "dim_guests.csv", guests)
    write_csv(DATA_DIR / "fact_reservations_2026.csv", reservations)
    print(f"Generated {len(PROPERTIES)} properties, {len(CHANNELS)} channels, {len(guests)} guests, {len(reservations)} reservations.")


if __name__ == "__main__":
    main()
