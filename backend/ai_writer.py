"""Groq-powered factual news summary and blog draft generation."""

from __future__ import annotations

import json
import html
import logging
from typing import Any, Dict, Optional

from groq import Groq

from backend.config import ConfigurationError, Settings


LOGGER = logging.getLogger(__name__)


class AIWriterError(RuntimeError):
    """Raised when the AI provider cannot produce a valid article."""


class GroqArticleWriter:
    def __init__(self, settings: Settings, client: Optional[Any] = None):
        settings.require_groq()
        self.settings = settings
        self.client = client or Groq(api_key=settings.groq_api_key)

    def generate(self, article: Dict[str, Any]) -> Dict[str, str]:
        prompt = (
            "Create an original, factual, SEO-friendly AI news summary and blog "
            "draft based only on the supplied source information. Do not invent "
            "facts, numbers, quotes, or claims. Clearly attribute the source "
            "and include a source link in the draft. Return valid JSON with "
            "summary, seo_title, seo_description, and draft_content. "
            "draft_content must be HTML with h2 and p elements. "
            "seo_title must be at most 60 characters and seo_description at most "
            "160 characters.\n\n"
            f"Source: {article['source_name']}\n"
            f"Source RSS URL: {article['source_url']}\n"
            f"Article URL: {article['link']}\n"
            f"Title: {article['title']}\n"
            f"Description: {article.get('description') or 'Not provided'}\n"
        )
        try:
            response = self.client.chat.completions.create(
                model=self.settings.groq_model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a careful AI news editor. Preserve factual "
                            "accuracy, avoid unsupported claims, and return JSON only."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.2,
            )
            content = response.choices[0].message.content
            result = json.loads(content)
        except (json.JSONDecodeError, KeyError, IndexError, AttributeError) as exc:
            LOGGER.exception("Groq returned invalid article JSON")
            raise AIWriterError("Groq returned invalid JSON") from exc
        except Exception as exc:
            LOGGER.exception("Groq article generation failed")
            raise AIWriterError("Groq article generation failed") from exc

        required = {"summary", "seo_title", "seo_description", "draft_content"}
        if not required.issubset(result) or any(
            not isinstance(result[key], str) or not result[key].strip()
            for key in required
        ):
            raise AIWriterError("Groq response omitted required article fields")
        if len(result["seo_title"]) > 60 or len(result["seo_description"]) > 160:
            raise AIWriterError("Groq response exceeded SEO length limits")
        result = {key: result[key].strip() for key in required}
        source_name = html.escape(article["source_name"])
        source_link = html.escape(article["link"], quote=True)
        attribution = (
            '<p>Source: <a href="'
            + source_link
            + '">'
            + source_name
            + "</a></p>"
        )
        if source_link not in result["draft_content"]:
            result["draft_content"] = result["draft_content"] + attribution
        return result
