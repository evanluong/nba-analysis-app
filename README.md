# NBA Stat Analysis

A web app that predicts each NBA player's stats for an upcoming game and explains the reasoning behind each prediction.

> **Status:** Section 2 (data). The backend fetches and caches NBA data; the home page is still a placeholder and predictions come in later sections.

## Stack

| Layer    | Tech                                        |
| -------- | ------------------------------------------- |
| Backend  | Python, FastAPI, Uvicorn                    |
| Frontend | React, TypeScript, Vite, Tailwind CSS v4    |
| Data     | [nba_api](https://github.com/swar/nba_api) (stats.nba.com) |
| Cache    | SQLite (stdlib `sqlite3`, key/value + TTL)  |

## Project structure

```
nba-analysis-app/
├── package.json          # root scripts: setup, dev, test, build
├── .env.example          # copy to .env
├── backend/
│   ├── requirements.txt
│   ├── run.py            # dev entrypoint (reads port from .env)
│   ├── pytest.ini        # test settings (live tests skipped by default)
│   ├── app/
│   │   ├── main.py       # FastAPI app, CORS, startup, error responses
│   │   ├── config.py     # settings loaded from .env
│   │   ├── db.py         # SQLite cache helpers
│   │   ├── seasons.py    # season names ("2026-27") and dates
│   │   ├── sources/      # talks to stats.nba.com: throttling, timeouts, retries, parsing
│   │   ├── services/     # cache first, then fetch, then fall back to a stale copy
│   │   └── routers/      # the /api/... endpoints
│   └── tests/            # offline tests (fake data) + live tests
├── frontend/
│   ├── vite.config.ts    # dev server + /api proxy to the backend
│   └── src/
│       ├── App.tsx       # home page
│       └── index.css     # Tailwind + dark theme tokens
└── data/                 # SQLite cache file (gitignored)
```

## Prerequisites

- Python 3.12+
- Node.js 20.19+ and npm

## Getting started

```bash
npm run setup   # installs Node + Python deps, creates backend/.venv and .env
npm run dev     # starts the API and the web app together
```

Then open **http://localhost:5173**.

- Web app: http://localhost:5173
- API health check: http://localhost:8000/api/health
- API docs (Swagger): http://localhost:8000/docs

Press `Ctrl+C` once to stop both.

## API endpoints

Full interactive docs: http://localhost:8000/docs

| Endpoint | What it returns |
| --- | --- |
| `GET /api/health` | Server and cache status |
| `GET /api/schedule?date=2026-12-19` | Games on a date (US Eastern), with status and scores. Defaults to today |
| `GET /api/teams` | All 30 teams and their ids |
| `GET /api/teams/{team_id}/roster?season=2026-27` | A team's roster |
| `GET /api/teams/advanced?season=2026-27&team_id=...` | Pace, offensive/defensive/net rating and Four Factors |
| `GET /api/players?search=curry` | Find player ids by name |
| `GET /api/players/{player_id}/gamelogs?seasons=2026-27,2025-26` | Game-by-game stats. Defaults to this season and last |
| `GET /api/injuries` | Not available yet: returns an empty list with the reason |

`season` defaults to the current season everywhere. Every data endpoint returns `{"data": ..., "meta": ...}`, and `meta` says where the data came from (`nba_api` or `cache`), when it was fetched, and whether it is `stale`.

### Caching and reliability

- Requests to stats.nba.com are spaced at least `NBA_API_MIN_DELAY_SECONDS` apart, time out after `NBA_API_TIMEOUT_SECONDS`, and are retried up to `NBA_API_MAX_RETRIES` times with growing waits (1s, 2s, 4s) on timeouts, HTTP 429 and server errors.
- Data is cached in SQLite. How long it stays fresh depends on how often it changes: today's schedule 5 minutes, current-season game logs 3 hours, rosters 12 hours, finished seasons 30 days.
- If stats.nba.com is down, the last cached copy is returned with `"stale": true`. With nothing cached, the endpoint returns `503`.

## Other commands

| Command           | What it does                     |
| ----------------- | -------------------------------- |
| `npm run dev:api` | Run only the FastAPI backend     |
| `npm run dev:web` | Run only the Vite frontend       |
| `npm test`        | Run backend tests (offline, fake data) |
| `npm run test:live` | Check the real stats.nba.com still works with our code |
| `npm run build`   | Production build of the frontend |

## Configuration

All settings live in `.env` at the project root (see `.env.example`):

| Variable            | Default                 | Purpose                          |
| ------------------- | ----------------------- | -------------------------------- |
| `APP_ENV`           | `development`           | Environment name                 |
| `BACKEND_PORT`      | `8000`                  | FastAPI port                     |
| `FRONTEND_PORT`     | `5173`                  | Vite dev server port             |
| `DATABASE_PATH`     | `data/cache.sqlite3`    | SQLite cache file                |
| `CACHE_TTL_SECONDS` | `21600`                 | Default cache lifetime (6 hours) |
| `CORS_ORIGINS`      | `http://localhost:5173` | Comma-separated allowed origins  |
| `NBA_API_TIMEOUT_SECONDS` | `30` | Give up on a stats.nba.com request after this long |
| `NBA_API_MIN_DELAY_SECONDS` | `0.6` | Minimum gap between stats.nba.com requests |
| `NBA_API_MAX_RETRIES` | `3` | Retries after a temporary failure |

In development the frontend calls `/api/...` and Vite proxies those requests to the backend, so the two always agree on ports.
