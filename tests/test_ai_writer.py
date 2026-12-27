import json
from types import SimpleNamespace

from backend.ai_writer import GroqArticleWriter
from backend.config import Settings


class FakeClient:
    def __init__(self, content):
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))
        self.content = content

    def create(self, **kwargs):
        message = SimpleNamespace(content=self.content)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def test_ai_writer_parses_valid_json():
    content = json.dumps(
        {
            "summary": "A factual summary.",
            "seo_title": "A useful AI news title",
            "seo_description": "A concise description.",
            "draft_content": "<h2>Heading</h2><p>Original content.</p>",
        }
    )
    writer = GroqArticleWriter(
        Settings(groq_api_key="test-key"), client=FakeClient(content)
    )
    article = {
        "source_name": "OpenAI",
        "source_url": "https://example.com/feed",
        "link": "https://example.com/story",
        "title": "A story",
        "description": "Description",
    }

    result = writer.generate(article)

    assert result["summary"] == "A factual summary."
    assert result["draft_content"].startswith("<h2>")
    assert "https://example.com/story" in result["draft_content"]
