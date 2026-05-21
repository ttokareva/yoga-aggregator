"""Data quality validators for crawled studio and schedule data."""

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

import httpx

from app.config import settings
from app.crawler.geocoder import GeoResult, geocode_address, point_in_bbox


PARKED_DOMAIN_PATTERNS = [
    r"domain.*for sale",
    r"купить.*домен",
    r"parked",
    r"coming soon",
    r"under construction",
    r"сайт в разработке",
]


@dataclass
class ValidationResult:
    ok: bool
    score: float = 0.0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class WebsiteCheck:
    ok: bool
    final_url: str | None = None
    status_code: int | None = None
    is_parked: bool = False
    has_schedule_hints: bool = False


def validate_website(url: str | None) -> WebsiteCheck:
    if not url or not url.strip():
        return WebsiteCheck(ok=False)

    parsed = urlparse(url if "://" in url else f"https://{url}")
    if not parsed.netloc:
        return WebsiteCheck(ok=False)

    normalized = f"{parsed.scheme or 'https'}://{parsed.netloc}{parsed.path or ''}"
    try:
        with httpx.Client(
            timeout=settings.request_timeout,
            follow_redirects=True,
            headers={"User-Agent": settings.user_agent},
        ) as client:
            resp = client.get(normalized)
            body = resp.text[:50000].lower()
            is_parked = any(
                re.search(p, body, re.IGNORECASE) for p in PARKED_DOMAIN_PATTERNS
            )
            schedule_hints = any(
                kw in body
                for kw in [
                    "расписание",
                    "schedule",
                    "занятия",
                    "classes",
                    "расписание занятий",
                    "timetable",
                ]
            )
            final = str(resp.url)
            same_domain = urlparse(final).netloc == urlparse(normalized).netloc
            ok = (
                resp.status_code < 400
                and not is_parked
                and same_domain
            )
            return WebsiteCheck(
                ok=ok,
                final_url=final,
                status_code=resp.status_code,
                is_parked=is_parked,
                has_schedule_hints=schedule_hints,
            )
    except httpx.HTTPError:
        return WebsiteCheck(ok=False)


def validate_location(
    address: str,
    city_name: str,
    bbox: tuple[float, float, float, float],
    existing_lat: float | None = None,
    existing_lon: float | None = None,
) -> tuple[ValidationResult, GeoResult | None]:
    min_lat, min_lon, max_lat, max_lon = bbox
    errors: list[str] = []
    warnings: list[str] = []

    if not address or len(address.strip()) < 10:
        errors.append("Адрес слишком короткий или отсутствует")
        return ValidationResult(ok=False, errors=errors), None

    geo: GeoResult | None = None
    if existing_lat is not None and existing_lon is not None:
        if point_in_bbox(existing_lat, existing_lon, min_lat, min_lon, max_lat, max_lon):
            geo = GeoResult(
                lat=existing_lat,
                lon=existing_lon,
                display_name=address,
                confidence=0.85,
            )
        else:
            errors.append("Сохранённые координаты вне границ города")
    else:
        geo = geocode_address(address, city_name)
        if not geo:
            errors.append("Не удалось геокодировать адрес")
            return ValidationResult(ok=False, errors=errors), None
        if not point_in_bbox(geo.lat, geo.lon, min_lat, min_lon, max_lat, max_lon):
            errors.append("Геокодированный адрес вне границ города")
            return ValidationResult(ok=False, errors=errors), geo
        if geo.confidence < 0.35:
            warnings.append("Низкая уверенность геокодирования")

    score = (geo.confidence if geo else 0) * 100
    return (
        ValidationResult(ok=len(errors) == 0, score=score, errors=errors, warnings=warnings),
        geo,
    )


def validate_schedule_freshness(
    classes: list[dict],
    last_modified: datetime | None = None,
) -> ValidationResult:
    """Ensure schedule has future classes and isn't stale."""
    now = datetime.now(timezone.utc)
    errors: list[str] = []
    warnings: list[str] = []

    future = [
        c
        for c in classes
        if c.get("starts_at") and c["starts_at"] > now
    ]
    if len(future) < settings.min_future_classes:
        errors.append(
            f"Недостаточно будущих занятий (найдено {len(future)}, нужно {settings.min_future_classes})"
        )

    max_age = timedelta(days=settings.max_schedule_age_days)
    old_classes = [
        c for c in future if c.get("starts_at") and c["starts_at"] - now > timedelta(days=60)
    ]
    if len(old_classes) == len(future) and len(future) > 0:
        warnings.append("Все занятия дальше 60 дней — проверьте парсер")

    if last_modified and now - last_modified > max_age:
        warnings.append("Источник не обновлялся более 14 дней")

    for c in classes:
        if not c.get("style") or c.get("style") == "other":
            warnings.append(f"Неопределённый стиль: {c.get('title', '?')}")
            break

    score = 0.0
    if future:
        with_price = sum(1 for c in future if c.get("price_rub"))
        with_style = sum(
            1 for c in future if c.get("style") and c["style"] != "other"
        )
        score = (
            40
            + min(30, len(future) * 3)
            + (20 if with_price else 0)
            + (10 * with_style / max(len(future), 1))
        )

    return ValidationResult(
        ok=len(errors) == 0,
        score=min(100, score),
        errors=errors,
        warnings=warnings,
    )


def compute_studio_quality_score(
    website_ok: bool,
    location_ok: bool,
    schedule_result: ValidationResult | None,
    has_phone: bool,
) -> float:
    score = 0.0
    if website_ok:
        score += 25
    if location_ok:
        score += 25
    if schedule_result and schedule_result.ok:
        score += schedule_result.score * 0.5
    elif schedule_result:
        score += schedule_result.score * 0.2
    if has_phone:
        score += 5
    return round(min(100, score), 1)
