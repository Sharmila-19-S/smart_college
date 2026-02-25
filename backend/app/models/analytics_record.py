from sqlalchemy import DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.utils.time import utc_now


class AnalyticsRecord(Base):
    __tablename__ = "analytics_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    bucket: Mapped[str] = mapped_column(String(12), index=True)  # daily|weekly|monthly
    label: Mapped[str] = mapped_column(String(30), index=True)
    energy_kwh: Mapped[float] = mapped_column(Float, default=0.0)
    cost_saved_inr: Mapped[float] = mapped_column(Float, default=0.0)
    zone_1: Mapped[float] = mapped_column(Float, default=0.0)
    zone_2: Mapped[float] = mapped_column(Float, default=0.0)
    zone_3: Mapped[float] = mapped_column(Float, default=0.0)
    zone_4: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), default=utc_now)
