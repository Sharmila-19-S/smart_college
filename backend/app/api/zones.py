from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.zone_state import ZoneState
from app.schemas.zones import ZonesResponse

router = APIRouter(tags=["zones"])


@router.get("/zones", response_model=ZonesResponse)
def get_zones(db: Session = Depends(get_db)):
    zones = db.scalars(select(ZoneState).order_by(ZoneState.zone_id)).all()
    active_zones = sum(1 for z in zones if z.students_count > 0)
    current_students = sum(z.students_count for z in zones)
    return ZonesResponse(zones=zones, active_zones=active_zones, current_students=current_students)
