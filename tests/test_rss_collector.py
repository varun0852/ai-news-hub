from types import SimpleNamespace

from backend.config import Settings
from backend.database import Database
from backend.rss_collector import FeedSource, collect_news


def test_collect_news_attributes_source_and_prevents_duplicates(
    tmp_path, monkeypatch
):
    feed = FeedSource("OpenAI", "https://example.com/feed")
    entry = SimpleNamespace(
        title="A test AI story",
        link="https://example.com/story",
        summary="A factual summary",
        published_parsed=(2026, 1, 2, 3, 4, 5, 0, 0, 0),
    )
    parsed = SimpleNamespace(bozo=False, entries=[entry])
    monkeypatch.setattr("backend.rss_collector.feedparser.parse", lambda url: parsed)
    database = Database(str(tmp_path / "news.db"))
    settings = Settings(database_path=str(tmp_path / "news.db"))

    first = collect_news(settings, database, feeds=[feed])
    second = collect_news(settings, database, feeds=[feed])

    assert first["inserted"] == 1
    assert second["duplicates"] == 1
    article = database.get_articles()[0]
    assert article["source_name"] == "OpenAI"
    assert article["source_url"] == feed.url
    assert article["link"] == entry.link
    assert article["description"] == entry.summary
    assert article["published_at"] == "2026-01-02T03:04:05+00:00"


def test_collect_news_skips_malformed_entries(tmp_path, monkeypatch):
    feed = FeedSource("OpenAI", "https://example.com/feed")
    entries = [
        SimpleNamespace(title="Missing link", summary="Summary"),
        SimpleNamespace(link="https://example.com/story", summary="Missing title"),
        SimpleNamespace(
            title="Invalid link",
            link="javascript:alert(1)",
            summary="Summary",
        ),
        SimpleNamespace(
            title="Valid story",
            link="https://example.com/valid",
            summary="Summary",
        ),
    ]
    parsed = SimpleNamespace(bozo=False, entries=entries)
    monkeypatch.setattr("backend.rss_collector.feedparser.parse", lambda url: parsed)
    database = Database(str(tmp_path / "news.db"))
    settings = Settings(database_path=str(tmp_path / "news.db"))

    result = collect_news(settings, database, feeds=[feed])

    assert result == {"inserted": 1, "duplicates": 0, "failures": 3}
    assert [article["link"] for article in database.get_articles()] == [
        "https://example.com/valid"
    ]


def test_collect_news_handles_unavailable_feed(tmp_path, monkeypatch):
    feed = FeedSource("Unavailable", "https://example.com/unavailable")

    def unavailable_feed(url):
        raise OSError("feed unavailable")

    monkeypatch.setattr(
        "backend.rss_collector.feedparser.parse", unavailable_feed
    )
    database = Database(str(tmp_path / "news.db"))
    settings = Settings(database_path=str(tmp_path / "news.db"))

    result = collect_news(settings, database, feeds=[feed])

    assert result == {"inserted": 0, "duplicates": 0, "failures": 1}
    assert database.get_articles() == []


def test_collect_news_handles_malformed_feed(tmp_path, monkeypatch):
    feed = FeedSource("Malformed", "https://example.com/malformed")
    parsed = SimpleNamespace(
        bozo=True,
        entries=[],
        bozo_exception=ValueError("invalid XML"),
    )
    monkeypatch.setattr("backend.rss_collector.feedparser.parse", lambda url: parsed)
    database = Database(str(tmp_path / "news.db"))
    settings = Settings(database_path=str(tmp_path / "news.db"))

    result = collect_news(settings, database, feeds=[feed])

    assert result == {"inserted": 0, "duplicates": 0, "failures": 1}
    assert database.get_articles() == []
