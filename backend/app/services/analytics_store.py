from __future__ import annotations

import random
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.analytics_record import AnalyticsRecord
from app.models.zone_state import ZoneState
from app.schemas.analytics import AnalyticsPoint, AnalyticsResponse, ZoneDistribution
from app.services.energy import COST_PER_KWH_INR, estimate_hourly_savings


HISTORICAL_DAYS = 30
ZONE_IDS = (1, 2, 3, 4)


@dataclass
class DailyRow:
    day: date
    record: AnalyticsRecord


def _parse_daily_label(label: str) -> date | None:
    try:
        return date.fromisoformat(label)
    except Exception:
        return None


def ensure_historical_month_seed(db: Session) -> None:
    """Seed exactly one month of *historical* fake daily data (up to yesterday).
    If rows already exist for a given day, they are left untouched.
    """
    today = date.today()
    start_day = today - timedelta(days=HISTORICAL_DAYS)

    existing = db.scalars(select(AnalyticsRecord).where(AnalyticsRecord.bucket == "daily")).all()
    existing_by_day = set()
    for row in existing:
        day = _parse_daily_label(row.label)
        if day is not None:
            existing_by_day.add(day)

    rnd = random.Random(20260224)
    inserted = 0
    for offset in range(HISTORICAL_DAYS):
        day = start_day + timedelta(days=offset)  # up to yesterday
        if day in existing_by_day:
            continue

        zone_vals = [round(rnd.uniform(10.0, 35.0), 2) for _ in ZONE_IDS]
        off_zones = rnd.randint(0, 4)
        energy_saved, _ = estimate_hourly_savings(off_zones)
        # Add slight variation while keeping values realistic for hourly estimate.
        energy_saved = round(max(0.0, energy_saved + rnd.uniform(0.0, 0.2)), 3)
        cost_saved = round(energy_saved * COST_PER_KWH_INR, 2)

        db.add(
            AnalyticsRecord(
                bucket="daily",
                label=day.isoformat(),
                energy_kwh=energy_saved,
                cost_saved_inr=cost_saved,
                zone_1=zone_vals[0],
                zone_2=zone_vals[1],
                zone_3=zone_vals[2],
                zone_4=zone_vals[3],
                created_at=datetime(day.year, day.month, day.day, 12, 0, tzinfo=timezone.utc),
            )
        )
        inserted += 1

    if inserted > 0:
        db.commit()


def upsert_today_realtime(db: Session, zones: list[ZoneState]) -> None:
    """Persist *real* analytics snapshot for today."""
    today_label = date.today().isoformat()
    record = db.scalar(
        select(AnalyticsRecord).where(
            AnalyticsRecord.bucket == "daily",
            AnalyticsRecord.label == today_label,
        )
    )

    off_zones = sum(1 for z in zones if not z.fan_on and not z.light_on)
    energy_saved, cost_saved = estimate_hourly_savings(off_zones)

    zone_scores = {}
    for z in zones:
        # Activity score combines students and device state to represent zone intensity.
        zone_scores[z.zone_id] = round(float(z.students_count * 5 + (8 if z.fan_on else 0) + (5 if z.light_on else 0)), 2)

    if record is None:
        record = AnalyticsRecord(bucket="daily", label=today_label)
        db.add(record)

    record.energy_kwh = energy_saved
    record.cost_saved_inr = cost_saved
    record.zone_1 = zone_scores.get(1, 0.0)
    record.zone_2 = zone_scores.get(2, 0.0)
    record.zone_3 = zone_scores.get(3, 0.0)
    record.zone_4 = zone_scores.get(4, 0.0)
    record.created_at = datetime.now(timezone.utc)


def _load_daily_rows(db: Session) -> list[DailyRow]:
    records = db.scalars(select(AnalyticsRecord).where(AnalyticsRecord.bucket == "daily")).all()
    parsed: list[DailyRow] = []
    for row in records:
        day = _parse_daily_label(row.label)
        if day is None:
            continue
        parsed.append(DailyRow(day=day, record=row))
    parsed.sort(key=lambda x: x.day)
    return parsed


def build_analytics_response(db: Session) -> AnalyticsResponse:
    daily_rows = _load_daily_rows(db)
    if not daily_rows:
        return AnalyticsResponse(
            daily=[],
            weekly=[],
            monthly=[],
            zone_distribution=[],
            zone_usage_frequency=[],
            heatmap=[],
        )

    recent_daily = daily_rows[-HISTORICAL_DAYS:]
    daily_points = [
        AnalyticsPoint(
            label=row.day.strftime("%d %b"),
            energy_kwh=row.record.energy_kwh,
            cost_saved_inr=row.record.cost_saved_inr,
        )
        for row in recent_daily
    ]

    weekly_agg = defaultdict(lambda: {"energy": 0.0, "cost": 0.0})
    monthly_agg = defaultdict(lambda: {"energy": 0.0, "cost": 0.0})
    zone_totals = defaultdict(float)
    zone_freq = defaultdict(float)
    heatmap_week_zone = defaultdict(lambda: defaultdict(float))

    for row in recent_daily:
        iso_year, iso_week, _ = row.day.isocalendar()
        week_key = f"{iso_year}-W{iso_week:02d}"
        month_key = row.day.strftime("%Y-%m")

        weekly_agg[week_key]["energy"] += row.record.energy_kwh
        weekly_agg[week_key]["cost"] += row.record.cost_saved_inr
        monthly_agg[month_key]["energy"] += row.record.energy_kwh
        monthly_agg[month_key]["cost"] += row.record.cost_saved_inr

        zone_vals = [row.record.zone_1, row.record.zone_2, row.record.zone_3, row.record.zone_4]
        for zone_idx, val in enumerate(zone_vals, start=1):
            zone_totals[zone_idx] += float(val)
            if val > 0:
                zone_freq[zone_idx] += 1
            heatmap_week_zone[week_key][zone_idx] += float(val)

    weekly_keys = sorted(weekly_agg.keys())[-8:]
    monthly_keys = sorted(monthly_agg.keys())[-12:]

    weekly_points = [
        AnalyticsPoint(
            label=wk,
            energy_kwh=round(weekly_agg[wk]["energy"], 3),
            cost_saved_inr=round(weekly_agg[wk]["cost"], 2),
        )
        for wk in weekly_keys
    ]
    monthly_points = [
        AnalyticsPoint(
            label=mk,
            energy_kwh=round(monthly_agg[mk]["energy"], 3),
            cost_saved_inr=round(monthly_agg[mk]["cost"], 2),
        )
        for mk in monthly_keys
    ]

    heatmap = []
    for wk in weekly_keys:
        for zone_idx in ZONE_IDS:
            heatmap.append(
                {
                    "x": wk,
                    "y": f"Z{zone_idx}",
                    "value": round(heatmap_week_zone[wk].get(zone_idx, 0.0), 2),
                }
            )

    return AnalyticsResponse(
        daily=daily_points,
        weekly=weekly_points,
        monthly=monthly_points,
        zone_distribution=[
            ZoneDistribution(zone=f"Zone {zone_idx}", value=round(zone_totals.get(zone_idx, 0.0), 2))
            for zone_idx in ZONE_IDS
        ],
        zone_usage_frequency=[
            ZoneDistribution(zone=f"Zone {zone_idx}", value=round(zone_freq.get(zone_idx, 0.0), 2))
            for zone_idx in ZONE_IDS
        ],
        heatmap=heatmap,
    )
