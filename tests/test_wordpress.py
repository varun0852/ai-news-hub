from unittest.mock import Mock

import pytest

from backend.config import ConfigurationError, Settings
from backend.wordpress import publish_article


def test_public_publishing_requires_explicit_opt_in():
    settings = Settings(
        wordpress_url="https://example.com",
        wordpress_username="editor",
        wordpress_application_password="app-password",
        wordpress_status="publish",
        allow_public_publishing=False,
    )

    with pytest.raises(ConfigurationError, match="ALLOW_PUBLIC_PUBLISHING"):
        publish_article({"title": "Test", "draft_content": "<p>Draft</p>"}, settings)


def test_draft_publish_uses_application_password():
    response = Mock()
    response.json.return_value = {"id": 17, "link": "https://example.com/post"}
    session = Mock()
    session.post.return_value = response
    settings = Settings(
        wordpress_url="https://example.com",
        wordpress_username="editor",
        wordpress_application_password="app-password",
        wordpress_status="draft",
    )

    result = publish_article(
        {
            "title": "Test",
            "seo_title": "SEO title",
            "seo_description": "Description",
            "draft_content": "<p>Draft</p>",
        },
        settings,
        session=session,
    )

    assert result["status"] == "draft"
    assert result["post_id"] == 17
    _, kwargs = session.post.call_args
    assert kwargs["auth"] == ("editor", "app-password")
    assert kwargs["json"]["status"] == "draft"
