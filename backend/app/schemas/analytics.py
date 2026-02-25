from pydantic import BaseModel


class AnalyticsPoint(BaseModel):
    label: str
    energy_kwh: float
    cost_saved_inr: float


class ZoneDistribution(BaseModel):
    zone: str
    value: float


class AnalyticsResponse(BaseModel):
    daily: list[AnalyticsPoint]
    weekly: list[AnalyticsPoint]
    monthly: list[AnalyticsPoint]
    zone_distribution: list[ZoneDistribution]
    zone_usage_frequency: list[ZoneDistribution]
    heatmap: list[dict]
