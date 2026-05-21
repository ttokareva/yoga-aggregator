"""Seed cities and initial studio sources."""

import json
from pathlib import Path

from app.cities import CITIES
from app.db.models import City, Studio, StudioStatus
from app.db.session import SessionLocal, init_db

SEED_DIR = Path(__file__).parent / "seeds"


def slugify(name: str) -> str:
    import re

    s = name.lower()
    s = re.sub(r"[^a-zа-яё0-9]+", "-", s, flags=re.IGNORECASE)
    return s.strip("-")[:200]


def seed():
    init_db()
    db = SessionLocal()
    try:
        for c in CITIES:
            existing = db.query(City).filter(City.slug == c["slug"]).first()
            if not existing:
                db.add(City(**c))

        db.commit()

        for city_data in CITIES:
            city = db.query(City).filter(City.slug == city_data["slug"]).first()
            seed_file = SEED_DIR / f"{city_data['slug']}_studios.json"
            if not seed_file.exists():
                continue

            studios = json.loads(seed_file.read_text(encoding="utf-8"))
            for s in studios:
                slug = slugify(s["name"])
                exists = (
                    db.query(Studio)
                    .filter(Studio.city_id == city.id, Studio.slug == slug)
                    .first()
                )
                if exists:
                    continue

                studio = Studio(
                    city_id=city.id,
                    slug=slug,
                    name=s["name"],
                    address=s["address"],
                    website_url=s.get("website"),
                    phone=s.get("phone"),
                    description=s.get("description"),
                    status=StudioStatus.PENDING.value,
                    crawl_source=s.get("parser", "generic"),
                    external_id=s.get("external_id"),
                    lat=s.get("lat"),
                    lon=s.get("lon"),
                )
                db.add(studio)

            db.commit()

        print("Seed completed.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
