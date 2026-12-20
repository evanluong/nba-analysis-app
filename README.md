# NBA Stat Analysis

A web app that predicts each NBA player's stats for an upcoming game and explains the reasoning behind each prediction.

> **Status:** Section 1 (project scaffold). The home page is a placeholder; predictions come in later sections.

## Stack

| Layer    | Tech                                        |
| -------- | ------------------------------------------- |
| Backend  | Python, FastAPI, Uvicorn                    |
| Frontend | React, TypeScript, Vite, Tailwind CSS v4    |
| Cache    | SQLite (stdlib `sqlite3`, key/value + TTL)  |

## Project structure

```
nba-analysis-app/
├── package.json          # root scripts: setup, dev, test, build
├── .env.example          # copy to .env
├── backend/
│   ├── requirements.txt
│   ├── run.py            # dev entrypoint (reads port from .env)
│   ├── app/
│   │   ├── main.py       # FastAPI app, CORS, startup
│   │   ├── config.py     # settings loaded from .env
│   │   ├── db.py         # SQLite cache helpers
│   │   └── routers/
│   │       └── health.py # GET /api/health
│   └── tests/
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

## Other commands

| Command           | What it does                     |
| ----------------- | -------------------------------- |
| `npm run dev:api` | Run only the FastAPI backend     |
| `npm run dev:web` | Run only the Vite frontend       |
| `npm test`        | Run backend tests (pytest)       |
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

In development the frontend calls `/api/...` and Vite proxies those requests to the backend, so the two always agree on ports.
