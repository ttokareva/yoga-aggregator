from datetime import datetime, timedelta, timezone

from sqlalchemy import text
from sqlalchemy.orm import Session, joinedload

from app.db.models import City, Studio, StudioStatus, YogaClass

STYLE_LABELS = {
    "vinyasa": "Виньяса",
    "hatha": "Хатха",
    "ashtanga": "Аштанга",
    "yin": "Инь-йога",
    "kundalini": "Кундалини",
    "iyengar": "Айенгар",
    "power": "Пауэр-йога",
    "restorative": "Восстановительная",
    "other": "Другое",
}

LEVEL_LABELS = {
    "beginner": "Начинающий",
    "intermediate": "Средний",
    "advanced": "Продвинутый",
    "all_levels": "Все уровни",
    "unknown": "Не указан",
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    from math import asin, cos, radians, sin, sqrt

    r = 6371
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    return round(2 * r * asin(sqrt(a)), 2)


def search_classes(
    db: Session,
    city_slug: str,
    style: str | None = None,
    level: str | None = None,
    lat: float | None = None,
    lon: float | None = None,
    radius_km: float = 15,
    days_ahead: int = 14,
    min_quality: float = 30,
):
    city = db.query(City).filter(City.slug == city_slug).first()
    if not city:
        return []

    now = datetime.now(timezone.utc)
    until = now + timedelta(days=days_ahead)

    q = (
        db.query(YogaClass)
        .join(Studio)
        .options(joinedload(YogaClass.studio).joinedload(Studio.city))
        .filter(
            Studio.city_id == city.id,
            Studio.status == StudioStatus.ACTIVE.value,
            Studio.data_quality_score >= min_quality,
            YogaClass.is_valid.is_(True),
            YogaClass.starts_at >= now,
            YogaClass.starts_at <= until,
        )
    )

    if style:
        q = q.filter(YogaClass.style == style)
    if level:
        q = q.filter(YogaClass.level == level)

    classes = q.order_by(YogaClass.starts_at).all()
    results = []

    for c in classes:
        dist = None
        if lat is not None and lon is not None and c.studio.lat and c.studio.lon:
            dist = haversine_km(lat, lon, c.studio.lat, c.studio.lon)
            if dist > radius_km:
                continue
        results.append((c, dist))

    if lat is not None and lon is not None:
        results.sort(key=lambda x: (x[1] if x[1] is not None else 9999, x[0].starts_at))
    else:
        results.sort(key=lambda x: x[0].starts_at)

    return results


def studios_with_distance(db: Session, city_slug: str, lat: float | None, lon: float | None):
    city = db.query(City).filter(City.slug == city_slug).first()
    if not city:
        return []

    studios = (
        db.query(Studio)
        .filter(
            Studio.city_id == city.id,
            Studio.status.in_([StudioStatus.ACTIVE.value, StudioStatus.PENDING.value]),
        )
        .all()
    )

    out = []
    for s in studios:
        dist = None
        if lat and lon and s.lat and s.lon:
            dist = haversine_km(lat, lon, s.lat, s.lon)
        out.append((s, dist))

    if lat and lon:
        out.sort(key=lambda x: x[1] if x[1] is not None else 9999)
    return out
