"""SQLite persistence for collected articles and publishing state."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from typing import Any, Dict, Iterator, List, Optional


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    def __init__(self, database_path: str):
        self.database_path = database_path
        Path(database_path).parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, check_same_thread=False)
        connection.row_factory = sqlite3.Row
        return connection

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self) -> None:
        with self._connection() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS articles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_name TEXT NOT NULL,
                    source_url TEXT NOT NULL,
                    title TEXT NOT NULL,
                    link TEXT NOT NULL UNIQUE,
                    description TEXT,
                    published_at TEXT,
                    summary TEXT,
                    seo_title TEXT,
                    seo_description TEXT,
                    draft_content TEXT,
                    publishing_status TEXT NOT NULL DEFAULT 'pending',
                    wordpress_post_id INTEGER,
                    wordpress_url TEXT,
                    wordpress_status TEXT,
                    email_status TEXT NOT NULL DEFAULT 'pending',
                    collected_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE UNIQUE INDEX IF NOT EXISTS idx_articles_link ON articles(link);
                """
            )

    def insert_article(self, article: Dict[str, Any]) -> bool:
        now = utc_now()
        values = {
            "source_name": article["source_name"],
            "source_url": article["source_url"],
            "title": article["title"],
            "link": article["link"],
            "description": article.get("description"),
            "published_at": article.get("published_at"),
            "collected_at": now,
            "updated_at": now,
        }
        columns = ", ".join(values)
        placeholders = ", ".join("?" for _ in values)
        sql = f"INSERT OR IGNORE INTO articles ({columns}) VALUES ({placeholders})"
        with self._connection() as connection:
            cursor = connection.execute(sql, tuple(values.values()))
            return cursor.rowcount == 1

    def get_article(self, article_id: int) -> Optional[Dict[str, Any]]:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM articles WHERE id = ?", (article_id,)
            ).fetchone()
        return dict(row) if row else None

    def get_articles(
        self, limit: int = 100, publishing_status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        query = "SELECT * FROM articles"
        parameters: List[Any] = []
        if publishing_status:
            query += " WHERE publishing_status = ?"
            parameters.append(publishing_status)
        query += " ORDER BY collected_at DESC LIMIT ?"
        parameters.append(max(1, min(limit, 500)))
        with self._connection() as connection:
            rows = connection.execute(query, parameters).fetchall()
        return [dict(row) for row in rows]

    def update_article(self, article_id: int, **values: Any) -> bool:
        allowed = {
            "summary",
            "seo_title",
            "seo_description",
            "draft_content",
            "publishing_status",
            "wordpress_post_id",
            "wordpress_url",
            "wordpress_status",
            "email_status",
        }
        updates = {key: value for key, value in values.items() if key in allowed}
        if not updates:
            return False
        updates["updated_at"] = utc_now()
        assignments = ", ".join(f"{key} = ?" for key in updates)
        parameters = list(updates.values()) + [article_id]
        with self._connection() as connection:
            cursor = connection.execute(
                f"UPDATE articles SET {assignments} WHERE id = ?", parameters
            )
            return cursor.rowcount == 1
