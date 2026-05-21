from datetime import datetime

from pydantic import BaseModel, Field


class CityOut(BaseModel):
    slug: str
    name_ru: str
    center_lat: float
    center_lon: float

    class Config:
        from_attributes = True


class StudioOut(BaseModel):
    id: int
    name: str
    address: str
    website_url: str | None
    phone: str | None
    lat: float | None
    lon: float | None
    status: str
    data_quality_score: float
    distance_km: float | None = None

    class Config:
        from_attributes = True


class YogaClassOut(BaseModel):
    id: int
    title: str
    style: str
    level: str
    starts_at: datetime
    duration_minutes: int | None
    price_rub: int | None
    instructor: str | None
    is_drop_in: bool
    studio: StudioOut
    distance_km: float | None = None

    class Config:
        from_attributes = True


class StyleOption(BaseModel):
    value: str
    label_ru: str


class LevelOption(BaseModel):
    value: str
    label_ru: str


class SearchParams(BaseModel):
    city: str = Field(..., description="slug города")
    style: str | None = None
    level: str | None = None
    lat: float | None = None
    lon: float | None = None
    radius_km: float = Field(default=15, le=50)
    days_ahead: int = Field(default=14, le=60)


class HealthOut(BaseModel):
    status: str
    studios_active: int
    classes_upcoming: int
