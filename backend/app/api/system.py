from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.activity_log import ActivityLog
from app.models.zone_state import ZoneState
from app.core.state import started_at

router = APIRouter(tags=["system"])


@router.get("/overview")
def overview(db: Session = Depends(get_db)):
    zones = db.scalars(select(ZoneState)).all()
    active_zones = sum(1 for z in zones if z.students_count > 0)
    current_students = sum(z.students_count for z in zones)
    total_saved_kwh = round(sum(0.115 for z in zones if not z.fan_on and not z.light_on), 3)
    total_cost_saved = round(total_saved_kwh * 8.0, 2)
    uptime_seconds = int((datetime.now(timezone.utc) - started_at).total_seconds())
    return {
        "total_energy_saved": total_saved_kwh,
        "total_cost_saved": total_cost_saved,
        "active_zones": active_zones,
        "current_students": current_students,
        "system_status": "Online",
        "esp_status": "Connected",
        "uptime_seconds": uptime_seconds,
    }


@router.get("/activity")
def activity(db: Session = Depends(get_db)):
    rows = db.scalars(select(ActivityLog).order_by(desc(ActivityLog.created_at)).limit(50)).all()
    return [{"id": r.id, "level": r.level, "message": r.message, "created_at": r.created_at.isoformat()} for r in rows]
