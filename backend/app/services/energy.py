from app.core.config import settings


COST_PER_KWH_INR = 8.0


def estimate_hourly_savings(off_zones: int) -> tuple[float, float]:
    watts_per_zone = settings.fan_watts + settings.light_watts
    saved_wh = off_zones * watts_per_zone
    saved_kwh = saved_wh / 1000.0
    cost_saved = saved_kwh * COST_PER_KWH_INR
    return round(saved_kwh, 3), round(cost_saved, 2)
