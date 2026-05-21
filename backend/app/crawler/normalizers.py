import re

from app.db.models import ClassLevel, YogaStyle

STYLE_KEYWORDS: dict[YogaStyle, list[str]] = {
    YogaStyle.VINYASA: [
        "виньяса",
        "vinyasa",
        "виньяса-флоу",
        "flow",
        "флоу",
        "power vinyasa",
    ],
    YogaStyle.HATHA: ["хатха", "hatha", "хатха-йога"],
    YogaStyle.ASHTANGA: ["аштанга", "ashtanga", "майсор", "mysore"],
    YogaStyle.YIN: ["инь", "yin"],
    YogaStyle.KUNDALINI: ["кундалини", "kundalini"],
    YogaStyle.IYENGAR: ["айенгар", "iyengar"],
    YogaStyle.POWER: ["power", "пауэр", "силовая"],
    YogaStyle.RESTORATIVE: ["ресторэйтив", "restorative", "восстановительн"],
}

LEVEL_KEYWORDS: dict[ClassLevel, list[str]] = {
    ClassLevel.BEGINNER: [
        "начинающ",
        "beginner",
        "новичок",
        "базовый",
        "level 1",
        "уровень 1",
        "для новичков",
    ],
    ClassLevel.INTERMEDIATE: [
        "средн",
        "intermediate",
        "level 2",
        "уровень 2",
    ],
    ClassLevel.ADVANCED: [
        "продвинут",
        "advanced",
        "level 3",
        "опытн",
    ],
    ClassLevel.ALL_LEVELS: [
        "все уровни",
        "all levels",
        "любой уровень",
        "open level",
        "общий",
    ],
}


def normalize_style(text: str) -> YogaStyle:
    t = text.lower()
    for style, keywords in STYLE_KEYWORDS.items():
        for kw in keywords:
            if kw in t:
                return style
    return YogaStyle.OTHER


def normalize_level(text: str) -> ClassLevel:
    t = text.lower()
    for level, keywords in LEVEL_KEYWORDS.items():
        for kw in keywords:
            if kw in t:
                return level
    return ClassLevel.UNKNOWN


def extract_price_rub(text: str) -> int | None:
    if not text:
        return None
    t = text.replace("\xa0", " ").lower()
    m = re.search(r"(\d[\d\s]{2,5})\s*(?:₽|руб|р\.?)", t)
    if m:
        return int(re.sub(r"\s", "", m.group(1)))
    m = re.search(r"(?:цена|стоимость|price)[:\s]*(\d[\d\s]{2,5})", t)
    if m:
        return int(re.sub(r"\s", "", m.group(1)))
    return None


def extract_duration_minutes(text: str) -> int | None:
    if not text:
        return None
    t = text.lower()
    m = re.search(r"(\d{2,3})\s*мин", t)
    if m:
        return int(m.group(1))
    m = re.search(r"(\d)\s*ч(?:ас)?", t)
    if m:
        return int(m.group(1)) * 60
    return None
