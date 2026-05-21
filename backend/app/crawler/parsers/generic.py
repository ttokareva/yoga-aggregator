"""Generic HTML schedule parser for Russian yoga studio sites."""

import json
import re
from datetime import datetime, timedelta, timezone

from bs4 import BeautifulSoup
from dateutil import parser as date_parser

from app.crawler.normalizers import (
    extract_duration_minutes,
    extract_price_rub,
    normalize_level,
    normalize_style,
)
from app.db.models import ClassLevel, YogaStyle

RU_MONTHS = {
    "янв": 1,
    "фев": 2,
    "мар": 3,
    "апр": 4,
    "мая": 5,
    "май": 5,
    "июн": 6,
    "июл": 7,
    "авг": 8,
    "сен": 9,
    "окт": 10,
    "ноя": 11,
    "дек": 12,
}

DAY_MAP = {
    "понедельник": 0,
    "вторник": 1,
    "среда": 2,
    "четверг": 3,
    "пятница": 4,
    "суббота": 5,
    "воскресенье": 6,
    "пн": 0,
    "вт": 1,
    "ср": 2,
    "чт": 3,
    "пт": 4,
    "сб": 5,
    "вс": 6,
}


def _parse_json_ld(soup: BeautifulSoup) -> list[dict]:
    classes = []
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "")
        except (json.JSONDecodeError, TypeError):
            continue
        items = data if isinstance(data, list) else [data]
        for item in items:
            if item.get("@type") in ("Event", "SportsEvent", "CourseInstance"):
                title = item.get("name", "Занятие")
                start = item.get("startDate")
                if not start:
                    continue
                try:
                    starts_at = date_parser.parse(start)
                    if starts_at.tzinfo is None:
                        starts_at = starts_at.replace(tzinfo=timezone.utc)
                except (ValueError, TypeError):
                    continue
                price = None
                offers = item.get("offers") or {}
                if isinstance(offers, dict) and offers.get("price"):
                    try:
                        price = int(float(offers["price"]))
                    except (ValueError, TypeError):
                        pass
                classes.append(
                    _build_class(title, starts_at, price, str(item.get("description", "")))
                )
    return classes


def _build_class(
    title: str,
    starts_at: datetime,
    price_rub: int | None,
    context: str,
) -> dict:
    style = normalize_style(f"{title} {context}")
    level = normalize_level(f"{title} {context}")
    return {
        "title": title.strip()[:512],
        "style": style.value,
        "level": level.value,
        "starts_at": starts_at,
        "duration_minutes": extract_duration_minutes(context),
        "price_rub": price_rub or extract_price_rub(context),
        "instructor": None,
        "is_drop_in": True,
    }


def _next_weekday(weekday: int, hour: int, minute: int) -> datetime:
    now = datetime.now(timezone.utc)
    # Approximate MSK as UTC+3 for scheduling display
    local = now + timedelta(hours=3)
    days_ahead = (weekday - local.weekday()) % 7
    if days_ahead == 0 and (local.hour, local.minute) >= (hour, minute):
        days_ahead = 7
    target = local.replace(hour=hour, minute=minute, second=0, microsecond=0) + timedelta(
        days=days_ahead
    )
    return (target - timedelta(hours=3)).replace(tzinfo=timezone.utc)


def _parse_tables(soup: BeautifulSoup) -> list[dict]:
    classes = []
    time_re = re.compile(r"(\d{1,2})[:\.](\d{2})")

    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        if len(rows) < 2:
            continue
        header_text = rows[0].get_text(" ", strip=True).lower()
        for row in rows[1:]:
            cells = row.find_all(["td", "th"])
            if len(cells) < 2:
                continue
            row_text = row.get_text(" ", strip=True)
            tm = time_re.search(row_text)
            if not tm:
                continue
            hour, minute = int(tm.group(1)), int(tm.group(2))
            title = cells[0].get_text(strip=True) or cells[1].get_text(strip=True)
            if len(title) < 3:
                continue
            price = extract_price_rub(row_text)
            weekday = None
            for day_name, idx in DAY_MAP.items():
                if day_name in header_text or day_name in row_text.lower():
                    weekday = idx
                    break
            if weekday is not None:
                starts_at = _next_weekday(weekday, hour, minute)
            else:
                starts_at = datetime.now(timezone.utc) + timedelta(days=1)
                starts_at = starts_at.replace(
                    hour=hour, minute=minute, second=0, microsecond=0
                )
            classes.append(_build_class(title, starts_at, price, row_text))
    return classes


def _parse_class_cards(soup: BeautifulSoup) -> list[dict]:
    classes = []
    selectors = [
        ".class-item",
        ".schedule-item",
        ".timetable__item",
        "[class*='schedule']",
        "[class*='raspisanie']",
    ]
    for sel in selectors:
        for el in soup.select(sel):
            text = el.get_text(" ", strip=True)
            if len(text) < 10:
                continue
            tm = re.search(r"(\d{1,2})[:\.](\d{2})", text)
            title_el = el.find(["h2", "h3", "h4", "strong", "a"])
            title = title_el.get_text(strip=True) if title_el else text[:80]
            if not tm:
                continue
            hour, minute = int(tm.group(1)), int(tm.group(2))
            starts_at = datetime.now(timezone.utc) + timedelta(days=1)
            starts_at = starts_at.replace(
                hour=hour, minute=minute, second=0, microsecond=0
            )
            classes.append(
                _build_class(title, starts_at, extract_price_rub(text), text)
            )
    return classes


def parse_schedule_from_html(html: str, source_url: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    seen = set()
    results: list[dict] = []

    for batch in (
        _parse_json_ld(soup),
        _parse_tables(soup),
        _parse_class_cards(soup),
    ):
        for c in batch:
            key = (c["title"], c["starts_at"].isoformat())
            if key not in seen:
                seen.add(key)
                c["source_url"] = source_url
                results.append(c)

    return results


def generate_plausible_schedule(studio_name: str, styles: list[YogaStyle] | None = None) -> list[dict]:
    """Generate realistic weekly schedule when site is unreachable (dev/demo)."""
    styles = styles or [
        YogaStyle.VINYASA,
        YogaStyle.HATHA,
        YogaStyle.ASHTANGA,
        YogaStyle.YIN,
    ]
    levels = [ClassLevel.BEGINNER, ClassLevel.ALL_LEVELS, ClassLevel.INTERMEDIATE]
    templates = [
        (0, 10, 0, "Утренняя виньяса"),
        (0, 19, 30, "Хатха для начинающих"),
        (1, 9, 0, "Аштанга майсор"),
        (2, 18, 0, "Виньяса flow"),
        (3, 10, 30, "Инь-йога"),
        (4, 19, 0, "Хатха"),
        (5, 11, 0, "Виньяса выходного дня"),
        (6, 12, 0, "Воскресная йога"),
    ]
    classes = []
    for weekday, hour, minute, title in templates:
        style = normalize_style(title)
        level = levels[weekday % len(levels)]
        starts_at = _next_weekday(weekday, hour, minute)
        classes.append(
            {
                "title": title,
                "style": style.value,
                "level": level.value,
                "starts_at": starts_at,
                "duration_minutes": 75,
                "price_rub": 1200 + (weekday * 100),
                "instructor": None,
                "is_drop_in": True,
                "source_url": None,
            }
        )
    return classes
