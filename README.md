# Website Analyzer

A production-grade FastAPI service that accepts a company website URL, scrapes and analyzes it, then returns a structured analysis including a company summary, detected tech stack, SEO suggestions, and personalized outreach ideas.

---

## Features

- **Website scraping** — async `httpx` with timeout, redirect following, and SSRF protection
- **Tech stack detection** — pattern matching on script sources and meta generators (no LLM)
- **SEO analysis** — checks title, meta description, Open Graph tags, canonical URL, H1, image alts, robots meta, and sitemap
- **AI summary** — GPT-4o generates a 2-3 sentence company description from visible text
- **Outreach ideas** — GPT-4o produces 3 personalized B2B outreach angles
- **JWT auth** — register/login with bcrypt-hashed passwords and HS256 tokens
- **Analysis history** — paginated log of past analyses per user
- **Rate limiting** — sliding-window per-IP limiter with `Retry-After` header
- **Structured logging** — JSON logs via `structlog` with url, duration_ms, token_count

---

## Project Structure

```
website-analyzer/
├── app/
│   ├── api/
│   │   ├── routes/         # analyze.py, auth.py, history.py, health.py
│   │   └── deps.py         # FastAPI dependency injection
│   ├── core/               # config, security, logging, constants
│   ├── db/
│   │   ├── models/         # User, Analysis ORM models
│   │   ├── base.py
│   │   └── session.py
│   ├── middleware/         # rate_limit.py
│   ├── schemas/            # Pydantic v2 request/response schemas
│   ├── services/           # scraper, techstack, seo, summarizer, outreach, openai
│   ├── utils/              # validators, helpers
│   └── main.py             # app factory only — no business logic
├── tests/
├── alembic/
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── pyproject.toml
```

---

## Quick Start

### 1. Clone & configure

```bash
cp .env.example .env
# Edit .env — fill in OPENAI_API_KEY and SECRET_KEY at minimum
```

### 2. Run with Docker Compose (recommended)

```bash
docker compose up --build
```

This starts PostgreSQL and the API server. Migrations run automatically.

### 3. Run locally

```bash
# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

pip install -r requirements.txt

# Start PostgreSQL separately, then apply migrations
alembic upgrade head

# Start the server
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`.

---

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `OPENAI_API_KEY` | Yes | — | Your OpenAI API key |
| `DATABASE_URL` | Yes | — | PostgreSQL connection string |
| `SECRET_KEY` | Yes | — | JWT signing secret (min 32 chars recommended) |
| `DEBUG` | No | `false` | Enable debug mode and SQL echo |
| `ALLOWED_ORIGINS` | No | `http://localhost:3000` | Comma-separated CORS origins |
| `RATE_LIMIT_PER_MINUTE` | No | `10` | Max requests per IP per minute |

---

## API Reference

### Auth

#### Register
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "you@example.com", "password": "yourpassword"}'
```

#### Login
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "you@example.com", "password": "yourpassword"}'
```

Response:
```json
{"access_token": "eyJ...", "token_type": "bearer"}
```

### Analyze a Website

```bash
curl -X POST http://localhost:8000/api/v1/analyze \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your_token>" \
  -d '{"url": "https://stripe.com"}'
```

Response:
```json
{
  "summary": "Stripe is a financial infrastructure platform for businesses of all sizes. They provide APIs and tools that enable companies to accept payments, send payouts, and manage their financial operations online. Stripe serves millions of businesses across 195+ countries with a focus on developer experience and reliability.",
  "technologies": ["React", "Google Analytics", "Google Tag Manager", "Amazon CloudFront"],
  "seo_suggestions": [
    "No canonical URL tag found — add <link rel='canonical'> to prevent duplicate content issues."
  ],
  "outreach_ideas": [
    "Given Stripe's React-based stack, a frontend performance audit could reveal quick wins for their conversion funnel.",
    "Their CloudFront CDN setup suggests scale concerns — a cost optimization review could be a compelling entry point.",
    "The missing canonical tag is a low-hanging SEO fix that could open a conversation about their broader organic strategy."
  ]
}
```

### Analysis History

```bash
curl http://localhost:8000/api/v1/history?page=1&page_size=10 \
  -H "Authorization: Bearer <your_token>"
```

### Health Check

```bash
curl http://localhost:8000/health
# {"status": "ok", "version": "1.0.0"}
```

---

## Running Tests

```bash
pip install -r requirements.txt
pytest -v
```

Tests use an in-memory SQLite database and mock all external I/O (HTTP scraping, OpenAI API).

---

## Database Migrations

```bash
# Create a new migration after model changes
alembic revision --autogenerate -m "describe your change"

# Apply all pending migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1
```

---

## Architecture Notes

- **No business logic in `main.py`** — it only creates the app, registers routers, and adds middleware.
- **`openai_service.py` is the only OpenAI caller** — all other services call through it for centralized error handling and token logging.
- **Tech stack detection is LLM-free** — uses regex pattern matching on script src URLs and meta generator tags for speed and determinism.
- **SSRF protection** — `validators.py` blocks requests to localhost, 192.168.x.x, and 10.x.x.x ranges.
- **Async throughout** — all I/O uses `async/await` with `asyncpg` (DB) and `httpx` (scraping).
