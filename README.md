# URL Shortener — DigitalOcean Demo

A production-ready URL shortener built with **Python 3 · Flask · PostgreSQL · Redis**.

---

## Architecture

```
┌────────────────────────────────────────────────────────────────┐
│                     Client / Browser                           │
└──────────────┬──────────────────────────────┬──────────────────┘
               │  POST /api/shorten            │  GET /{alias}
               ▼                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        Flask App                                │
│                                                                 │
│  ┌──────────────────────┐    ┌──────────────────────────────┐  │
│  │     API Routes       │    │     Redirect Route           │  │
│  │  POST /api/shorten   │    │     GET /<alias>             │  │
│  │  GET  /api/urls/:id  │    │  1. Check Redis cache        │  │
│  │  DEL  /api/urls/:id  │    │  2. Cache miss → hit DB      │  │
│  └──────────┬───────────┘    │  3. Populate cache           │  │
│             │                │  4. Increment access_count   │  │
│             ▼                │  5. 302 redirect             │  │
│  ┌──────────────────────┐    └──────────────┬───────────────┘  │
│  │     URLService       │◄───────────────────┘                 │
│  │  - create()          │                                      │
│  │  - resolve()         │                                      │
│  │  - metadata()        │                                      │
│  │  - delete()          │                                      │
│  └────────┬─────────────┘                                      │
│           │                                                    │
│    ┌──────▼──────┐   ┌──────────────────┐                     │
│    │CacheService │   │    SQLAlchemy     │                     │
│    │ (Redis)     │   │  (with_for_update │                     │
│    │ set/get/del │   │   for race safety)│                     │
│    └──────┬──────┘   └────────┬─────────┘                     │
└──────────┼────────────────────┼────────────────────────────────┘
           │                    │
     ┌─────▼──────┐      ┌──────▼────────┐
     │   Redis    │      │  PostgreSQL   │
     │ DO Managed │      │  DO Managed   │
     │ TTL: 1h    │      │  urls table   │
     │ url:{alias}│      │  access_count │
     └────────────┘      └───────────────┘
```

**Cache strategy**

| Event | Cache action |
|---|---|
| Create URL | `SET url:{alias} → original_url` with TTL = min(1h, expires_at) |
| Redirect hit | Check cache → redirect immediately; DB update for `access_count` |
| Cache miss | Query DB → cache result → redirect |
| Delete URL | `DEL url:{alias}` + DB delete |

**Race condition / collision safety**

- Auto-aliases: pre-check for existence before insert; PostgreSQL `UNIQUE` constraint as final guard; retry up to 5 times.
- Custom aliases: single `INSERT` with `UNIQUE` constraint; `IntegrityError` → `409 Conflict`.
- Concurrent redirects: `SELECT ... FOR UPDATE` prevents lost updates on `access_count`.

---

## API Reference

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/shorten` | Create a short URL |
| `GET` | `/{alias}` | Redirect to original URL |
| `GET` | `/api/urls/{alias}` | Get URL metadata |
| `DELETE` | `/api/urls/{alias}` | Delete a URL |
| `GET` | `/api/health` | Health check |

### POST /api/shorten

```json
{
  "url":   "https://example.com/very/long/path",
  "alias": "my-link",     // optional custom alias
  "ttl":   3600           // optional TTL in seconds
}
```

**Response 201**
```json
{
  "alias":        "my-link",
  "short_url":    "http://localhost:5000/my-link",
  "original_url": "https://example.com/very/long/path",
  "created_at":   "2024-01-01T00:00:00+00:00",
  "expires_at":   "2024-01-01T01:00:00+00:00",
  "access_count": 0
}
```

---

## Setup

### 1. Local (Docker Compose)

```bash
git clone <repo>
cd url-shortener
cp .env.example .env    # edit with your DO credentials or leave defaults for Docker
docker compose up --build
```

App runs at `http://localhost:5000`.

### 2. Local (bare Python — needs running PG + Redis)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env    # fill in DATABASE_URL, REDIS_HOST, etc.
python run.py
```

### 3. DigitalOcean Managed Databases

Set in `.env`:

```
DATABASE_URL=postgresql://user:pass@your-do-pg-host:25060/urlshortener?sslmode=require
REDIS_HOST=your-do-redis-host
REDIS_PORT=25061
REDIS_PASSWORD=your-redis-password
REDIS_SSL=true
BASE_URL=https://your-droplet-ip
```

---

## Running Tests

```bash
# With real PG + Redis running (or via docker compose)
TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/urlshortener_test \
REDIS_HOST=localhost \
pytest tests/ -v
```

---

## CI/CD (GitHub Actions)

| Workflow | Trigger | Action |
|---|---|---|
| `ci.yml` | Every push / PR to main | Spin up PG + Redis, run pytest |
| `auto-pr.yml` | Push to any non-main branch | Automatically open a PR to `main` |

> **Note:** `auto-pr.yml` requires the repo's **Settings → Actions → Workflow permissions** to be set to *"Read and write permissions"*.

---

## Project Structure

```
url-shortener/
├── app/
│   ├── __init__.py          # App factory — wires Flask, DB, Redis
│   ├── config.py            # Config classes (reads from env)
│   ├── extensions.py        # SQLAlchemy instance
│   ├── models.py            # URL ORM model
│   ├── routes/
│   │   ├── api.py           # REST API endpoints
│   │   └── frontend.py      # Demo UI + redirect handler
│   ├── services/
│   │   ├── url_service.py   # Business logic
│   │   └── cache_service.py # Redis abstraction
│   └── utils/
│       └── shortener.py     # Alias generator (Base62)
├── templates/
│   └── index.html           # Bootstrap demo UI
├── tests/
│   ├── conftest.py
│   ├── test_unit.py         # Alias generation
│   └── test_integration.py  # Full API + redirect
├── .github/workflows/
│   ├── ci.yml
│   └── auto-pr.yml
├── .env.example             # Template — never commit .env
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── requirements-dev.txt
```
