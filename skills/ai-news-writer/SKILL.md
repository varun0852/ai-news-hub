---
name: ai-news-writer
description: Generate original, factual, source-attributed AI news summaries and drafts.
---

# AI News Writer

Use this skill for Groq-generated AI news summaries and blog drafts.

1. Supply only the stored source title, description, source name, source RSS
   URL, and original article URL.
2. Prohibit invented facts, numbers, quotes, or claims.
3. Return JSON with `summary`, `seo_title`, `seo_description`, and
   `draft_content`.
4. Keep `seo_title` at or below 60 characters and `seo_description` at or below
   160 characters.
5. Include clear source attribution and a link in the draft.
6. Reject malformed or incomplete provider responses.
