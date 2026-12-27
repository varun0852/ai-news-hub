# AI News Hub

AI News Hub is a FastAPI and Streamlit application that collects AI news RSS
items, stores them in SQLite, generates factual SEO-oriented drafts with Groq,
publishes them to WordPress through the REST API, and sends an SMTP
notification after successful publishing.

## Architecture

- `backend/main.py` - FastAPI routes and application lifecycle
- `backend/rss_collector.py` - RSS collection and duplicate prevention
- `backend/database.py` - SQLite storage and publishing status
- `backend/ai_writer.py` - Groq summary and blog draft generation
- `backend/wordpress.py` - WordPress REST publishing
- `backend/email_notifier.py` - SMTP notification
- `backend/scheduler.py` - twice-daily Asia/Kolkata schedule
- `dashboard/app.py` - mobile-friendly Streamlit dashboard
- `skills/` - six Claude Code skills
- `tests/` - automated tests

## Setup

1. Create and activate a Python virtual environment:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and provide your own values. Never commit
   `.env`. Every credential is read from an environment variable.

4. Start the API:

   ```bash
   uvicorn backend.main:app --reload
   ```

5. Start the dashboard in another terminal:

   ```bash
   streamlit run dashboard/app.py
   ```

The dashboard reads `API_URL` and `API_KEY` and refreshes automatically every
30 seconds. Set `API_KEY` to a strong, unique value and send it in the
`X-API-Key` header when calling protected API routes.

## RSS sources

The collector includes OpenAI, Google AI, Hugging Face, MIT Technology Review,
TechCrunch AI, and VentureBeat AI. Each stored article retains its source name,
source RSS URL, original article URL, title, description, and collection time.

## Publishing safety

`WORDPRESS_STATUS` defaults to `draft`. Public publishing is blocked unless:

```dotenv
WORDPRESS_STATUS=publish
ALLOW_PUBLIC_PUBLISHING=true
```

The application password is used as the password in HTTP Basic authentication
to the WordPress REST API. WordPress Application Passwords must be enabled on
the site. The application only sends email after WordPress returns a
successful post response.

## Scheduler

APScheduler runs collection at 08:00 and 20:00 every day in the
`Asia/Kolkata` timezone. The scheduler starts with the FastAPI application.
Collection is also available through `POST /collect`.

## API

- `GET /health` - service health
- `GET /articles?limit=100&publishing_status=pending` - list articles (API key)
- `GET /articles/{id}` - get one article (API key)
- `POST /collect` - collect RSS feeds now (API key)
- `POST /articles/{id}/generate` - generate Groq summary and draft (API key)
- `POST /articles/{id}/publish` - generate when needed, publish, then email (API key)

## Testing

```bash
pytest -q
```

The tests use temporary SQLite databases and mocked external services. They do
not require Groq, WordPress, SMTP, or network access.

## Operational notes

- The database is created automatically at `DATABASE_PATH`.
- Duplicate article URLs are prevented with a unique database index.
- Collection errors are logged and reported by source.
- Groq generation rejects missing fields and unsafe SEO length limits.
- WordPress and SMTP failures are stored in publishing/email status fields.
- Secrets must be supplied through environment variables or `.env`.