from backend.config import Settings
from backend.database import Database
from backend.scheduler import create_scheduler


def test_scheduler_has_morning_and_evening_jobs(tmp_path):
    settings = Settings(database_path=str(tmp_path / "news.db"))
    database = Database(settings.database_path)
    scheduler = create_scheduler(settings, database)

    assert {job.id for job in scheduler.get_jobs()} == {
        "collect-ai-news-8",
        "collect-ai-news-20",
    }
    assert str(scheduler.timezone) == "Asia/Kolkata"
