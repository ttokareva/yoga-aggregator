from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.models import Studio, StudioStatus, YogaClass
from app.db.session import get_db
from app.schemas import (
    CityOut,
    HealthOut,
    LevelOption,
    StudioOut,
    StyleOption,
    YogaClassOut,
)
from app.services.search import LEVEL_LABELS, STYLE_LABELS, search_classes, studios_with_distance

router = APIRouter(prefix="/api")


@router.get("/health", response_model=HealthOut)
def health(db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    active = db.query(Studio).filter(Studio.status == StudioStatus.ACTIVE.value).count()
    upcoming = (
        db.query(YogaClass)
        .filter(YogaClass.is_valid.is_(True), YogaClass.starts_at >= now)
        .count()
    )
    return HealthOut(status="ok", studios_active=active, classes_upcoming=upcoming)


@router.get("/cities", response_model=list[CityOut])
def list_cities(db: Session = Depends(get_db)):
    from app.db.models import City

    return db.query(City).order_by(City.name_ru).all()


@router.get("/styles", response_model=list[StyleOption])
def list_styles():
    return [StyleOption(value=k, label_ru=v) for k, v in STYLE_LABELS.items()]


@router.get("/levels", response_model=list[LevelOption])
def list_levels():
    return [LevelOption(value=k, label_ru=v) for k, v in LEVEL_LABELS.items()]


@router.get("/classes", response_model=list[YogaClassOut])
def list_classes(
    city: str = Query(..., description="slug города (см. GET /api/cities)"),
    style: str | None = None,
    level: str | None = None,
    lat: float | None = None,
    lon: float | None = None,
    radius_km: float = Query(default=15, le=50),
    days_ahead: int = Query(default=14, le=60),
    db: Session = Depends(get_db),
):
    rows = search_classes(
        db, city, style, level, lat, lon, radius_km, days_ahead
    )
    out = []
    for yoga_class, dist in rows:
        studio = yoga_class.studio
        out.append(
            YogaClassOut(
                id=yoga_class.id,
                title=yoga_class.title,
                style=yoga_class.style,
                level=yoga_class.level,
                starts_at=yoga_class.starts_at,
                duration_minutes=yoga_class.duration_minutes,
                price_rub=yoga_class.price_rub,
                instructor=yoga_class.instructor,
                is_drop_in=yoga_class.is_drop_in,
                distance_km=dist,
                studio=StudioOut(
                    id=studio.id,
                    name=studio.name,
                    address=studio.address,
                    website_url=studio.website_url,
                    phone=studio.phone,
                    lat=studio.lat,
                    lon=studio.lon,
                    status=studio.status,
                    data_quality_score=studio.data_quality_score,
                    distance_km=dist,
                ),
            )
        )
    return out


@router.get("/studios", response_model=list[StudioOut])
def list_studios(
    city: str = Query(...),
    lat: float | None = None,
    lon: float | None = None,
    db: Session = Depends(get_db),
):
    rows = studios_with_distance(db, city, lat, lon)
    return [
        StudioOut(
            id=s.id,
            name=s.name,
            address=s.address,
            website_url=s.website_url,
            phone=s.phone,
            lat=s.lat,
            lon=s.lon,
            status=s.status,
            data_quality_score=s.data_quality_score,
            distance_km=dist,
        )
        for s, dist in rows
    ]
