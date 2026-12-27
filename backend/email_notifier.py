"""SMTP email notifications for successful WordPress publishing."""

from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage
from typing import Any, Dict

from backend.config import Settings


LOGGER = logging.getLogger(__name__)


class EmailNotificationError(RuntimeError):
    """Raised when an SMTP notification cannot be sent."""


def send_published_notification(
    article: Dict[str, Any],
    wordpress_result: Dict[str, Any],
    settings: Settings,
    smtp_client: Any = None,
) -> None:
    settings.require_email()
    message = EmailMessage()
    message["Subject"] = f"AI News Hub: published {article['title']}"
    message["From"] = settings.smtp_from
    message["To"] = settings.smtp_to
    message.set_content(
        "A new AI News Hub article was successfully published to WordPress.\n\n"
        f"Title: {article['title']}\n"
        f"Source: {article['source_name']} ({article['link']})\n"
        f"WordPress: {wordpress_result['url']}\n"
        f"Status: {wordpress_result['status']}\n"
    )

    try:
        if smtp_client is not None:
            client = smtp_client
            client.send_message(message)
            return
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as client:
            if settings.smtp_use_tls:
                client.starttls()
            if settings.smtp_username:
                client.login(settings.smtp_username, settings.smtp_password)
            client.send_message(message)
    except Exception as exc:
        LOGGER.exception("SMTP notification failed")
        raise EmailNotificationError("SMTP notification failed") from exc
