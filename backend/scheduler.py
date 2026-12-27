"""APScheduler jobs for twice-daily RSS collection."""

from __future__ import annotations

import logging
from zoneinfo import ZoneInfo

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from backend.config import Settings
from backend.database import Database
from backend.rss_collector import collect_news


LOGGER = logging.getLogger(__name__)
KOLKATA = ZoneInfo("Asia/Kolkata")


def scheduled_collection(settings: Settings, database: Database) -> None:
    LOGGER.info("Starting scheduled AI news collection")
    result = collect_news(settings, database)
    LOGGER.info("Scheduled collection complete: %s", result)


def create_scheduler(settings: Settings, database: Database) -> BackgroundScheduler:
    scheduler = BackgroundScheduler(timezone=KOLKATA)
    for hour in (8, 20):
        scheduler.add_job(
            scheduled_collection,
            trigger=CronTrigger(hour=hour, minute=0, timezone=KOLKATA),
            args=(settings, database),
            id=f"collect-ai-news-{hour}",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )
    return scheduler
