"""FastAPI application and HTTP API for AI News Hub."""

from __future__ import annotations

from contextlib import asynccontextmanager
import logging
import secrets
from typing import Any, Dict, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query

from backend.ai_writer import AIWriterError, GroqArticleWriter
from backend.config import ConfigurationError, Settings
from backend.database import Database
from backend.email_notifier import EmailNotificationError, send_published_notification
from backend.rss_collector import collect_news
from backend.scheduler import create_scheduler
from backend.wordpress import WordPressError, publish_article


LOGGER = logging.getLogger(__name__)


def create_app(settings: Optional[Settings] = None) -> FastAPI:
    settings = settings or Settings.load()
    database = Database(settings.database_path)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        scheduler = create_scheduler(settings, database)
        scheduler.start()
        app.state.scheduler = scheduler
        LOGGER.info("AI News Hub scheduler started")
        try:
            yield
        finally:
            scheduler.shutdown(wait=False)
            LOGGER.info("AI News Hub scheduler stopped")

    app = FastAPI(
        title="AI News Hub",
        description="Collect, write, and publish factual AI news.",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.database = database

    def require_api_key(
        x_api_key: Optional[str] = Header(default=None, alias="X-API-Key"),
    ) -> None:
        try:
            settings.require_api_key()
        except ConfigurationError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        if x_api_key is None or not secrets.compare_digest(
            x_api_key, settings.api_key
        ):
            raise HTTPException(status_code=401, detail="Invalid or missing API key")

    protected = [Depends(require_api_key)]

    def require_article(article_id: int) -> Dict[str, Any]:
        article = database.get_article(article_id)
        if article is None:
            raise HTTPException(status_code=404, detail="Article not found")
        return article

    def generate(article: Dict[str, Any]) -> Dict[str, Any]:
        try:
            generated = GroqArticleWriter(settings).generate(article)
        except (ConfigurationError, AIWriterError) as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        database.update_article(article["id"], **generated)
        return database.get_article(article["id"]) or article

    @app.get("/health")
    def health() -> Dict[str, str]:
        return {"status": "ok"}

    @app.get("/articles", dependencies=protected)
    def articles(
        limit: int = Query(default=100, ge=1, le=500),
        publishing_status: Optional[str] = Query(default=None),
    ) -> Dict[str, Any]:
        return {
            "articles": database.get_articles(
                limit=limit, publishing_status=publishing_status
            )
        }

    @app.get("/articles/{article_id}", dependencies=protected)
    def article(article_id: int) -> Dict[str, Any]:
        return require_article(article_id)

    @app.post("/collect", dependencies=protected)
    def collect() -> Dict[str, int]:
        try:
            return collect_news(settings, database)
        except Exception as exc:
            LOGGER.exception("Collection request failed")
            raise HTTPException(status_code=500, detail="Collection failed") from exc

    @app.post("/articles/{article_id}/generate", dependencies=protected)
    def generate_article(article_id: int) -> Dict[str, Any]:
        return generate(require_article(article_id))

    @app.post("/articles/{article_id}/publish", dependencies=protected)
    def publish(article_id: int) -> Dict[str, Any]:
        article = require_article(article_id)
        if not article.get("draft_content"):
            article = generate(article)
        try:
            wordpress_result = publish_article(article, settings)
        except (ConfigurationError, WordPressError) as exc:
            database.update_article(article["id"], publishing_status="failed")
            raise HTTPException(status_code=502, detail=str(exc)) from exc

        database.update_article(
            article["id"],
            publishing_status="published",
            wordpress_post_id=wordpress_result["post_id"],
            wordpress_url=wordpress_result["url"],
            wordpress_status=wordpress_result["status"],
        )
        try:
            send_published_notification(article, wordpress_result, settings)
        except (ConfigurationError, EmailNotificationError) as exc:
            database.update_article(article["id"], email_status="failed")
            raise HTTPException(
                status_code=502,
                detail=f"WordPress publish succeeded, email failed: {exc}",
            ) from exc

        database.update_article(article["id"], email_status="sent")
        return {
            "article_id": article["id"],
            "wordpress": wordpress_result,
            "email_status": "sent",
        }

    return app


app = create_app()
