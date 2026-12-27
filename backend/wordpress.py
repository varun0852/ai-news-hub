"""WordPress REST API publishing with Application Password authentication."""

from __future__ import annotations

import logging
from typing import Any, Dict

import requests

from backend.config import Settings


LOGGER = logging.getLogger(__name__)


class WordPressError(RuntimeError):
    """Raised when WordPress publishing fails."""


def publish_article(
    article: Dict[str, Any],
    settings: Settings,
    session: Any = None,
) -> Dict[str, Any]:
    settings.require_wordpress()
    if not article.get("draft_content"):
        raise WordPressError("Article draft content is required")

    client = session or requests.Session()
    endpoint = f"{settings.wordpress_url}/wp-json/wp/v2/posts"
    payload = {
        "title": article.get("seo_title") or article["title"],
        "content": article["draft_content"],
        "excerpt": article.get("seo_description") or "",
        "status": settings.wordpress_status,
    }
    try:
        response = client.post(
            endpoint,
            json=payload,
            auth=(
                settings.wordpress_username,
                settings.wordpress_application_password,
            ),
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError) as exc:
        LOGGER.exception("WordPress publishing failed")
        raise WordPressError("WordPress publishing failed") from exc

    if not isinstance(data.get("id"), int) or not data.get("link"):
        raise WordPressError("WordPress response omitted post ID or URL")
    return {
        "post_id": data["id"],
        "url": data["link"],
        "status": settings.wordpress_status,
    }
