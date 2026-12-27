---
name: blog-publisher
description: Publish AI News Hub drafts to WordPress safely.
---

# Blog Publisher

Use this skill for WordPress REST API publishing.

1. Verify the draft content and WordPress configuration.
2. Use `WORDPRESS_STATUS=draft` unless public publishing is explicitly enabled.
3. Require `ALLOW_PUBLIC_PUBLISHING=true` when `WORDPRESS_STATUS=publish`.
4. Authenticate with WordPress username and Application Password.
5. Send the post title, HTML content, excerpt, and validated status.
6. Store post ID, URL, and status only after a successful REST response.
7. On failure, mark publishing status failed and log the error.
