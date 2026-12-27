from unittest.mock import Mock

from backend.config import Settings
from backend.email_notifier import send_published_notification


def test_email_notification_is_sent_after_publish():
    smtp_client = Mock()
    settings = Settings(
        smtp_host="smtp.example.com",
        smtp_from="hub@example.com",
        smtp_to="owner@example.com",
    )
    article = {
        "title": "Test",
        "source_name": "OpenAI",
        "link": "https://example.com/story",
    }
    wordpress_result = {
        "url": "https://blog.example.com/post",
        "status": "draft",
    }

    send_published_notification(
        article, wordpress_result, settings, smtp_client=smtp_client
    )

    message = smtp_client.send_message.call_args.args[0]
    assert message["From"] == settings.smtp_from
    assert message["To"] == settings.smtp_to
    assert "https://blog.example.com/post" in message.get_content()
