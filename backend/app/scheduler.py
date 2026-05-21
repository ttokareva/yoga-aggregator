"""Periodic crawler scheduler for all configured cities."""

import logging
import time

import schedule

from app.cities import CITY_SLUGS
from app.config import settings
from app.crawler.runner import CrawlerRunner
from app.db.seed import seed

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("scheduler")


def crawl_city(city_slug: str, full: bool = True):
    logger.info("Starting crawl for %s", city_slug)
    runner = CrawlerRunner(city_slug, schedules_only=not full, allow_demo=True)
    runner.run_crawl()


def crawl_all(full: bool = True):
    for city in CITY_SLUGS:
        try:
            crawl_city(city, full=full)
        except Exception:
            logger.exception("Crawl failed for %s", city)


def main():
    logger.info("Seeding database on startup...")
    seed()

    crawl_all(full=True)

    days = settings.crawl_interval_days
    schedule.every(days).days.do(crawl_all)

    logger.info("Scheduler: полное обновление каждые %s дн.", days)
    while True:
        schedule.run_pending()
        time.sleep(60)


if __name__ == "__main__":
    main()
