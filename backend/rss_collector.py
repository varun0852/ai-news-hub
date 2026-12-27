"""RSS feed collection with source attribution and duplicate prevention."""

from dataclasses import dataclass
from datetime import datetime, timezone
import logging
from typing import Any, Dict, Iterable, List
from urllib.parse import urlsplit

import feedparser

from backend.config import Settings
from backend.database import Database


LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class FeedSource:
    name: str
    url: str


FEEDS = (
    FeedSource("OpenAI", "https://openai.com/news/rss.xml"),
    FeedSource("Google AI", "https://blog.google/technology/ai/rss/"),
    FeedSource("Hugging Face", "https://huggingface.co/blog/feed.xml"),
    FeedSource(
        "MIT Technology Review",
        "https://www.technologyreview.com/feed/",
    ),
    FeedSource("TechCrunch AI", "https://techcrunch.com/category/artificial-intelligence/feed/"),
    FeedSource("VentureBeat AI", "https://venturebeat.com/category/ai/feed/"),
)


def _published_at(entry: Any) -> str:
    parsed = getattr(entry, "published_parsed", None)
    if parsed is None:
        return ""
    try:
        return datetime(*parsed[:6], tzinfo=timezone.utc).isoformat()
    except (TypeError, ValueError):
        return ""


def _entry_text(entry: Any, *names: str) -> str:
    for name in names:
        value = getattr(entry, name, "")
        if value:
            return str(value)
    return ""


def _valid_url(value: str) -> bool:
    if any(character.isspace() for character in value):
        return False
    try:
        parsed = urlsplit(value)
        _ = parsed.port
        return (
            parsed.scheme in {"http", "https"}
            and bool(parsed.netloc)
            and bool(parsed.hostname)
        )
    except ValueError:
        return False


def collect_news(
    settings: Settings,
    database: Database,
    feeds: Iterable[FeedSource] = FEEDS,
) -> Dict[str, int]:
    """Collect feeds and return counts for inserted, duplicate, and failed entries."""
    inserted = 0
    duplicates = 0
    failures = 0
    for source in feeds:
        try:
            parsed = feedparser.parse(source.url)
            if getattr(parsed, "bozo", False) and not getattr(parsed, "entries", []):
                raise ValueError(
                    getattr(parsed, "bozo_exception", "Unable to parse feed")
                )
            entries = getattr(parsed, "entries", [])
            for entry in entries:
                link = _entry_text(entry, "link")
                title = _entry_text(entry, "title")
                if not link or not title or not _valid_url(link):
                    LOGGER.warning("Skipping incomplete article from %s", source.name)
                    failures += 1
                    continue
                article = {
                    "source_name": source.name,
                    "source_url": source.url,
                    "title": title,
                    "link": link,
                    "description": _entry_text(entry, "summary", "description"),
                    "published_at": _published_at(entry),
                }
                if database.insert_article(article):
                    inserted += 1
                else:
                    duplicates += 1
        except Exception as exc:
            failures += 1
            LOGGER.exception("Failed to collect RSS feed %s: %s", source.name, exc)
    return {
        "inserted": inserted,
        "duplicates": duplicates,
        "failures": failures,
    }
