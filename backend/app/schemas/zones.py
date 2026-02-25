from datetime import datetime
from pydantic import BaseModel


class ZoneStateOut(BaseModel):
    zone_id: int
    students_count: int
    fan_on: bool
    light_on: bool
    manual_override: bool
    updated_at: datetime

    class Config:
        from_attributes = True


class ZonesResponse(BaseModel):
    zones: list[ZoneStateOut]
    active_zones: int
    current_students: int
