---
name: email-notifier
description: Send SMTP notifications after successful WordPress publishing.
---

# Email Notifier

Use this skill for successful publishing notifications.

1. Send email only after WordPress has returned a successful post response.
2. Read SMTP host, port, credentials, sender, recipient, and TLS setting from
   environment variables.
3. Include the article title, source, original URL, WordPress URL, and status.
4. Store `email_status=sent` only after SMTP accepts the message.
5. Store `email_status=failed` and surface a clear error on SMTP failure.
6. Never log credentials or secret values.
