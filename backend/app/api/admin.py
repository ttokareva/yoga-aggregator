import os
from datetime import datetime, timezone

from fastapi import APIRouter, Header, HTTPException

from app.cities import CITY_SLUGS
from app.crawler.runner import CrawlerRunner
from app.db.seed import seed

router = APIRouter(prefix="/api/admin", tags=["admin"])


def _check_admin(x_admin_key: str | None):
    expected = os.environ.get("ADMIN_KEY", "")
    if not expected or x_admin_key != expected:
        raise HTTPException(status_code=401, detail="Unauthorized")


@router.post("/crawl")
def run_crawl(
    x_admin_key: str | None = Header(default=None),
    full: bool = True,
):
    """Запуск краулера по всем городам (для cron / первичного наполнения)."""
    _check_admin(x_admin_key)
    seed()
    results = []
    for slug in CITY_SLUGS:
        runner = CrawlerRunner(slug, schedules_only=not full, allow_demo=True)
        run = runner.run_crawl()
        results.append(
            {
                "city": slug,
                "classes_found": run.classes_found,
                "studios_updated": run.studios_updated,
                "errors": run.errors,
            }
        )
    return {"status": "ok", "finished_at": datetime.now(timezone.utc).isoformat(), "cities": results}
