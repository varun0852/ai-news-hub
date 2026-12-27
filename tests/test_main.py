from fastapi.testclient import TestClient

import backend.main as main_module
from backend.config import Settings
from backend.main import create_app


def test_health_and_articles_api(tmp_path):
    settings = Settings(
        database_path=str(tmp_path / "news.db"),
        api_key="test-api-key",
    )
    client = TestClient(create_app(settings))

    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/articles").status_code == 401
    assert (
        client.get(
            "/articles", headers={"X-API-Key": "wrong-api-key"}
        ).status_code
        == 401
    )
    assert client.get(
        "/articles", headers={"X-API-Key": "test-api-key"}
    ).json() == {"articles": []}


def test_api_key_configuration_error_is_clear(tmp_path):
    settings = Settings(database_path=str(tmp_path / "news.db"))
    client = TestClient(create_app(settings))

    response = client.get("/articles")

    assert response.status_code == 503
    assert response.json() == {"detail": "API_KEY is required"}


def test_all_sensitive_routes_require_api_key(tmp_path):
    settings = Settings(
        database_path=str(tmp_path / "news.db"),
        api_key="test-api-key",
    )
    client = TestClient(create_app(settings))

    for method, path in (
        ("GET", "/articles"),
        ("GET", "/articles/1"),
        ("POST", "/collect"),
        ("POST", "/articles/1/generate"),
        ("POST", "/articles/1/publish"),
    ):
        response = client.request(method, path)
        assert response.status_code == 401
        assert response.json() == {"detail": "Invalid or missing API key"}


def test_invalid_api_key_is_rejected_on_all_sensitive_routes(tmp_path):
    settings = Settings(
        database_path=str(tmp_path / "news.db"),
        api_key="test-api-key",
    )
    client = TestClient(create_app(settings))

    for method, path in (
        ("GET", "/articles"),
        ("GET", "/articles/1"),
        ("POST", "/collect"),
        ("POST", "/articles/1/generate"),
        ("POST", "/articles/1/publish"),
    ):
        response = client.request(
            method,
            path,
            headers={"X-API-Key": "invalid-api-key"},
        )
        assert response.status_code == 401
        assert response.json() == {"detail": "Invalid or missing API key"}


def test_valid_api_key_allows_all_sensitive_routes(tmp_path, monkeypatch):
    settings = Settings(
        database_path=str(tmp_path / "news.db"),
        api_key="test-api-key",
    )
    app = create_app(settings)
    client = TestClient(app)
    database = app.state.database
    database.insert_article(
        {
            "source_name": "Test",
            "source_url": "https://example.com/feed",
            "title": "Test",
            "link": "https://example.com/article",
        }
    )
    article_id = database.get_articles()[0]["id"]
    database.update_article(article_id, draft_content="<p>Draft</p>")

    monkeypatch.setattr(
        main_module,
        "collect_news",
        lambda settings, database: {
            "inserted": 1,
            "duplicates": 0,
            "failures": 0,
        },
    )

    class FakeWriter:
        def __init__(self, settings):
            pass

        def generate(self, article):
            return {
                "summary": "Summary",
                "seo_title": "SEO title",
                "seo_description": "SEO description",
                "draft_content": "<p>Generated draft</p>",
            }

    monkeypatch.setattr(main_module, "GroqArticleWriter", FakeWriter)
    monkeypatch.setattr(
        main_module,
        "publish_article",
        lambda article, settings: {
            "post_id": 17,
            "url": "https://example.com/post",
            "status": "draft",
        },
    )
    monkeypatch.setattr(
        main_module,
        "send_published_notification",
        lambda article, wordpress_result, settings: None,
    )

    headers = {"X-API-Key": "test-api-key"}
    assert client.get("/articles", headers=headers).status_code == 200
    assert client.get(
        f"/articles/{article_id}", headers=headers
    ).status_code == 200
    assert client.post("/collect", headers=headers).json() == {
        "inserted": 1,
        "duplicates": 0,
        "failures": 0,
    }
    assert client.post(
        f"/articles/{article_id}/generate", headers=headers
    ).status_code == 200
    assert client.post(
        f"/articles/{article_id}/publish", headers=headers
    ).json() == {
        "article_id": article_id,
        "wordpress": {
            "post_id": 17,
            "url": "https://example.com/post",
            "status": "draft",
        },
        "email_status": "sent",
    }
