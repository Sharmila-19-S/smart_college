from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    filename: str
    input_url: str
    media_type: str
    zone_counts: dict[str, int]
    active_zones: list[int]
    estimated_energy_saved: float
    estimated_cost_saved: float


class ManualControlIn(BaseModel):
    zone_id: int = Field(ge=1, le=4)
    fan_on: bool
    light_on: bool
    manual_override: bool = True


class IpCamDetectIn(BaseModel):
    camera_url: str = Field(min_length=1, max_length=2048)
