---
name: news-collector
description: Collect and deduplicate AI news RSS articles with source attribution.
---

# News Collector

Use this skill when collecting AI news or investigating collection failures.

1. Use the configured RSS sources in `backend/rss_collector.py`.
2. Preserve source name, source RSS URL, article URL, title, description, and
   publication time.
3. Never overwrite an existing article. The database unique URL index prevents
   duplicates.
4. Skip incomplete entries and log the source and reason.
5. Return counts for inserted, duplicate, and failed entries.
6. Run `pytest -q tests/test_rss_collector.py` after collector changes.
