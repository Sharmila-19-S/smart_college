from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.control import ManualControlIn
from app.services.ws_manager import ws_manager
from app.services.zone_control import manual_zone_control

router = APIRouter(tags=["control"])


@router.post("/manual-control")
async def manual_control(payload: ManualControlIn, db: Session = Depends(get_db)):
    zone = manual_zone_control(db, payload.zone_id, payload.fan_on, payload.light_on, payload.manual_override)
    if zone is None:
        raise HTTPException(status_code=404, detail="Zone not found")

    await ws_manager.broadcast_json(
        {
            "type": "manual_control",
            "zone_id": zone.zone_id,
            "fan_on": zone.fan_on,
            "light_on": zone.light_on,
            "manual_override": zone.manual_override,
        }
    )
    return {"ok": True, "zone_id": zone.zone_id, "fan_on": zone.fan_on, "light_on": zone.light_on, "manual_override": zone.manual_override}
