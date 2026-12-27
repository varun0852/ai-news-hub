from pathlib import Path
from unittest.mock import Mock

import requests
from streamlit.testing.v1 import AppTest


def test_dashboard_reads_api_key_from_environment(monkeypatch):
    monkeypatch.setenv("API_KEY", "test-api-key")
    captured = {}

    def fake_get(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        response = Mock()
        response.json.return_value = {"articles": []}
        return response

    monkeypatch.setattr(requests, "get", fake_get)

    dashboard_path = Path(__file__).parents[1] / "dashboard" / "app.py"
    app = AppTest.from_file(dashboard_path)
    app.run(timeout=20)

    assert len(app.exception) == 0
    assert captured["url"] == "http://localhost:8000/articles"
    assert captured["headers"] == {"X-API-Key": "test-api-key"}
