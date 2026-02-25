from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import engine
from app.models.activity_log import ActivityLog
from app.models.zone_state import ZoneState
from app.services.analytics_store import ensure_historical_month_seed


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    with Session(engine) as db:
        _seed_zones(db)
        ensure_historical_month_seed(db)
        if not db.scalar(select(ActivityLog.id).limit(1)):
            db.add(ActivityLog(level="INFO", message="System initialized"))
            db.commit()


def _seed_zones(db: Session):
    existing = db.scalars(select(ZoneState)).all()
    if existing:
        return
    for z in range(1, 5):
        db.add(ZoneState(zone_id=z, students_count=0, fan_on=False, light_on=False, manual_override=False))
    db.commit()
