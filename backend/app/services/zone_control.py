from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.activity_log import ActivityLog
from app.models.zone_state import ZoneState
from app.services.analytics_store import upsert_today_realtime
from app.services.energy import estimate_hourly_savings
from app.services.esp_client import trigger_zone_devices


def apply_detection_to_zones(
    db: Session,
    zone_counts: dict[str, int],
    force_trigger: bool = False,
    reset_manual_override: bool = False,
) -> tuple[list[int], float, float]:
    zones = db.scalars(select(ZoneState).order_by(ZoneState.zone_id)).all()
    for zone in zones:
        if reset_manual_override:
            zone.manual_override = False
        count = int(zone_counts.get(str(zone.zone_id), 0))
        zone.students_count = count
        if not zone.manual_override:
            desired_on = count > 0
            fan_changed = zone.fan_on != desired_on
            light_changed = zone.light_on != desired_on
            zone.fan_on = desired_on
            zone.light_on = desired_on
            # Avoid repeated HTTP calls when the state has not changed.
            if force_trigger or fan_changed or light_changed:
                trigger_zone_devices(zone.zone_id, zone.fan_on, zone.light_on)

    active_zones = [z.zone_id for z in zones if z.students_count > 0]
    off_zones = sum(1 for z in zones if not z.fan_on and not z.light_on)
    energy_saved, cost_saved = estimate_hourly_savings(off_zones)

    # Persist live daily analytics snapshot (real data from current state).
    upsert_today_realtime(db, zones)
    db.add(ActivityLog(level="INFO", message=f"Detection applied. Active zones: {active_zones}"))
    db.commit()
    return active_zones, energy_saved, cost_saved


def manual_zone_control(db: Session, zone_id: int, fan_on: bool, light_on: bool, manual_override: bool):
    zone = db.scalar(select(ZoneState).where(ZoneState.zone_id == zone_id))
    if zone is None:
        return None

    fan_changed = zone.fan_on != fan_on
    light_changed = zone.light_on != light_on
    override_changed = zone.manual_override != manual_override
    zone.fan_on = fan_on
    zone.light_on = light_on
    zone.manual_override = manual_override
    if fan_changed or light_changed or override_changed:
        trigger_zone_devices(zone.zone_id, zone.fan_on, zone.light_on)
    zones = db.scalars(select(ZoneState).order_by(ZoneState.zone_id)).all()
    upsert_today_realtime(db, zones)
    db.add(ActivityLog(level="INFO", message=f"Manual control zone {zone_id}: fan={fan_on}, light={light_on}, override={manual_override}"))
    db.commit()
    db.refresh(zone)
    return zone
