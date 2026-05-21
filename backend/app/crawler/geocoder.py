"""Geocoding via OpenStreetMap Nominatim (works in Russia without VPN)."""

import time
from dataclasses import dataclass

import httpx

from app.config import settings

_last_request = 0.0
_MIN_INTERVAL = 1.1  # Nominatim usage policy


@dataclass
class GeoResult:
    lat: float
    lon: float
    display_name: str
    confidence: float


def _rate_limit():
    global _last_request
    elapsed = time.time() - _last_request
    if elapsed < _MIN_INTERVAL:
        time.sleep(_MIN_INTERVAL - elapsed)
    _last_request = time.time()


def geocode_address(address: str, city_name: str) -> GeoResult | None:
    query = f"{address}, {city_name}, Россия"
    _rate_limit()

    with httpx.Client(timeout=settings.request_timeout) as client:
        resp = client.get(
            "https://nominatim.openstreetmap.org/search",
            params={
                "q": query,
                "format": "json",
                "limit": 1,
                "countrycodes": "ru",
            },
            headers={"User-Agent": settings.user_agent},
        )
        if resp.status_code != 200:
            return None
        data = resp.json()
        if not data:
            return None
        item = data[0]
        importance = float(item.get("importance", 0.5))
        return GeoResult(
            lat=float(item["lat"]),
            lon=float(item["lon"]),
            display_name=item.get("display_name", address),
            confidence=min(1.0, importance * 1.5),
        )


def point_in_bbox(
    lat: float,
    lon: float,
    min_lat: float,
    min_lon: float,
    max_lat: float,
    max_lon: float,
) -> bool:
    return min_lat <= lat <= max_lat and min_lon <= lon <= max_lon
