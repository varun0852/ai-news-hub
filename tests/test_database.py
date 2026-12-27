from contextlib import closing
import sqlite3

import pytest

import backend.database as database_module
from backend.database import Database


def test_insert_and_duplicate_prevention(tmp_path):
    database = Database(str(tmp_path / "news.db"))
    article = {
        "source_name": "OpenAI",
        "source_url": "https://example.com/feed",
        "title": "Test article",
        "link": "https://example.com/article",
        "description": "Description",
    }

    assert database.insert_article(article) is True
    assert database.insert_article(article) is False
    assert len(database.get_articles()) == 1


def test_update_article_status(tmp_path):
    database = Database(str(tmp_path / "news.db"))
    database.insert_article(
        {
            "source_name": "OpenAI",
            "source_url": "https://example.com/feed",
            "title": "Test",
            "link": "https://example.com/test",
        }
    )
    article = database.get_articles()[0]

    assert database.update_article(
        article["id"], publishing_status="published", wordpress_post_id=42
    )
    updated = database.get_article(article["id"])
    assert updated["publishing_status"] == "published"
    assert updated["wordpress_post_id"] == 42


def test_connections_are_closed_on_success_and_exception(tmp_path, monkeypatch):
    real_connect = sqlite3.connect
    connections = []

    class TrackingConnection(sqlite3.Connection):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.closed = False

        def close(self):
            self.closed = True
            super().close()

    def tracked_connect(*args, **kwargs):
        kwargs["factory"] = TrackingConnection
        connection = real_connect(*args, **kwargs)
        connections.append(connection)
        return connection

    monkeypatch.setattr(database_module.sqlite3, "connect", tracked_connect)

    database = Database(str(tmp_path / "news.db"))
    article = {
        "source_name": "OpenAI",
        "source_url": "https://example.com/feed",
        "title": "Test",
        "link": "https://example.com/article",
    }

    assert database.insert_article(article) is True
    article_id = database.get_articles()[0]["id"]
    assert database.get_article(article_id) is not None
    assert database.update_article(article_id, summary="Original") is True
    assert all(connection.closed for connection in connections)

    with closing(database._connect()) as connection:
        with connection:
            connection.execute(
                """
                CREATE TRIGGER fail_article_update
                BEFORE UPDATE ON articles
                BEGIN
                    SELECT RAISE(ABORT, 'forced failure');
                END
                """
            )

    with pytest.raises(sqlite3.IntegrityError, match="forced failure"):
        database.update_article(article_id, summary="Changed")

    assert all(connection.closed for connection in connections)
    assert database.get_article(article_id)["summary"] == "Original"
