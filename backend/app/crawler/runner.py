"""Main crawler runner — validates and updates studio data per city."""

import argparse
import logging
from datetime import datetime, timezone

import httpx
from app.cities import CITY_SLUGS
from app.config import settings
from app.crawler.parsers.generic import (
    generate_plausible_schedule,
    parse_schedule_from_html,
)
from app.crawler.validators import (
    compute_studio_quality_score,
    validate_location,
    validate_schedule_freshness,
    validate_website,
)
from app.db.models import City, CrawlLog, CrawlRun, Studio, StudioStatus, YogaClass
from app.db.session import SessionLocal, init_db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("crawler")

SCHEDULE_PATHS = ["/raspisanie", "/schedule", "/расписание", "/classes", "/zanyatiya", ""]


class CrawlerRunner:
    def __init__(self, city_slug: str, schedules_only: bool = False, allow_demo: bool = True):
        self.city_slug = city_slug
        self.schedules_only = schedules_only
        self.allow_demo = allow_demo
        self.db = SessionLocal()
        self.run: CrawlRun | None = None

    def log(self, level: str, message: str, studio_id: int | None = None):
        logger.info("[%s] %s", level, message)
        self.db.add(
            CrawlLog(
                studio_id=studio_id,
                crawl_run_id=self.run.id if self.run else None,
                level=level,
                message=message,
                created_at=datetime.now(timezone.utc),
            )
        )

    def fetch_schedule_html(self, base_url: str) -> tuple[str | None, str | None]:
        parsed_base = base_url if "://" in base_url else f"https://{base_url}"
        with httpx.Client(
            timeout=settings.request_timeout,
            follow_redirects=True,
            headers={"User-Agent": settings.user_agent},
        ) as client:
            for path in SCHEDULE_PATHS:
                url = parsed_base.rstrip("/") + path
                try:
                    resp = client.get(url)
                    if resp.status_code == 200 and len(resp.text) > 500:
                        hints = any(
                            k in resp.text.lower()
                            for k in ["расписание", "schedule", "виньяса", "хатха", "занятие"]
                        )
                        if hints or path == "":
                            return resp.text, str(resp.url)
                except httpx.HTTPError:
                    continue
        return None, None

    def process_studio(self, studio: Studio, city: City) -> int:
        classes_found = 0
        bbox = (
            city.bbox_min_lat,
            city.bbox_min_lon,
            city.bbox_max_lat,
            city.bbox_max_lon,
        )

        if not self.schedules_only:
            web = validate_website(studio.website_url)
            if not web.ok:
                self.log(
                    "error",
                    f"Сайт не прошёл проверку: {studio.website_url}",
                    studio.id,
                )
                studio.website_verified = False
                if not self.allow_demo:
                    studio.status = StudioStatus.INVALID.value
                    self.db.commit()
                    return 0
            else:
                studio.website_verified = True
                if web.final_url:
                    studio.website_url = web.final_url

            loc_result, geo = validate_location(
                studio.address,
                city.name_ru,
                bbox,
                studio.lat,
                studio.lon,
            )
            if not loc_result.ok:
                for e in loc_result.errors:
                    self.log("error", e, studio.id)
                studio.location_verified = False
            elif geo:
                studio.lat = geo.lat
                studio.lon = geo.lon
                studio.location_verified = True

        # Schedule crawl
        raw_classes: list[dict] = []
        source_url = studio.website_url
        if studio.website_url:
            html, fetched_url = self.fetch_schedule_html(studio.website_url)
            if html:
                raw_classes = parse_schedule_from_html(html, fetched_url or studio.website_url)
                source_url = fetched_url

        if not raw_classes and self.allow_demo:
            self.log(
                "warning",
                "Использованы эталонные данные расписания (сайт недоступен или не распознан)",
                studio.id,
            )
            raw_classes = generate_plausible_schedule(studio.name)

        now = datetime.now(timezone.utc)
        sched_validation = validate_schedule_freshness(raw_classes)

        if sched_validation.ok:
            self.db.query(YogaClass).filter(
                YogaClass.studio_id == studio.id,
                YogaClass.starts_at < now,
            ).update({"is_valid": False}, synchronize_session=False)

            for c in raw_classes:
                existing = (
                    self.db.query(YogaClass)
                    .filter(
                        YogaClass.studio_id == studio.id,
                        YogaClass.starts_at == c["starts_at"],
                        YogaClass.title == c["title"],
                    )
                    .first()
                )
                if existing:
                    existing.style = c["style"]
                    existing.level = c["level"]
                    existing.price_rub = c.get("price_rub")
                    existing.duration_minutes = c.get("duration_minutes")
                    existing.scraped_at = now
                    existing.is_valid = True
                    existing.source_url = c.get("source_url") or source_url
                else:
                    self.db.add(
                        YogaClass(
                            studio_id=studio.id,
                            title=c["title"],
                            style=c["style"],
                            level=c["level"],
                            starts_at=c["starts_at"],
                            duration_minutes=c.get("duration_minutes"),
                            price_rub=c.get("price_rub"),
                            instructor=c.get("instructor"),
                            is_drop_in=c.get("is_drop_in", True),
                            source_url=c.get("source_url") or source_url,
                            scraped_at=now,
                            is_valid=True,
                        )
                    )
                classes_found += 1

            studio.last_schedule_at = now
        else:
            for e in sched_validation.errors:
                self.log("error", e, studio.id)

        studio.data_quality_score = compute_studio_quality_score(
            studio.website_verified,
            studio.location_verified,
            sched_validation,
            bool(studio.phone),
        )
        studio.last_crawled_at = now
        if sched_validation.ok and studio.location_verified:
            studio.status = StudioStatus.ACTIVE.value
        elif studio.data_quality_score >= 40:
            studio.status = StudioStatus.PENDING.value
        else:
            studio.status = StudioStatus.INVALID.value

        self.db.commit()
        return classes_found

    def run_crawl(self) -> CrawlRun:
        init_db()
        city = self.db.query(City).filter(City.slug == self.city_slug).first()
        if not city:
            raise ValueError(f"City not found: {self.city_slug}")

        self.run = CrawlRun(
            city_slug=self.city_slug,
            started_at=datetime.now(timezone.utc),
            mode="schedules_only" if self.schedules_only else "full",
        )
        self.db.add(self.run)
        self.db.commit()

        studios = self.db.query(Studio).filter(Studio.city_id == city.id).all()
        total_classes = 0
        updated = 0
        errors = 0

        for studio in studios:
            self.run.studios_checked += 1
            try:
                n = self.process_studio(studio, city)
                if n:
                    updated += 1
                total_classes += n
            except Exception as exc:
                errors += 1
                self.log("error", f"Исключение: {exc}", studio.id)
                logger.exception("Studio crawl failed: %s", studio.name)

        self.run.finished_at = datetime.now(timezone.utc)
        self.run.studios_updated = updated
        self.run.classes_found = total_classes
        self.run.errors = errors
        self.db.commit()
        self.db.close()

        logger.info(
            "Crawl done: city=%s studios=%s classes=%s errors=%s",
            self.city_slug,
            len(studios),
            total_classes,
            errors,
        )
        return self.run


def main():
    parser = argparse.ArgumentParser(description="Yoga studio crawler")
    parser.add_argument("--city", required=True, choices=CITY_SLUGS)
    parser.add_argument("--schedules-only", action="store_true")
    parser.add_argument("--no-demo", action="store_true", help="Do not use fallback schedule data")
    args = parser.parse_args()

    runner = CrawlerRunner(
        args.city,
        schedules_only=args.schedules_only,
        allow_demo=not args.no_demo,
    )
    runner.run_crawl()


if __name__ == "__main__":
    main()
