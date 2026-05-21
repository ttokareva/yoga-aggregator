"""Weekly crawl job for Render cron / manual runs."""

from app.db.seed import seed
from app.scheduler import crawl_all

if __name__ == "__main__":
    seed()
    crawl_all(full=True)
    print("Weekly crawl completed.")
