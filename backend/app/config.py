"""App settings, read from the project-root .env file (see .env.example)."""
import os
from pathlib import Path
from typing import List

from dotenv import load_dotenv

# backend/app/config.py -> parents[0]=app, [1]=backend, [2]=project root
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


def _path(value: str) -> Path:
    """Resolve relative paths against the project root, not the current folder."""
    p = Path(value)
    return p if p.is_absolute() else PROJECT_ROOT / p


class Settings:
    app_version: str = "0.1.0"
    env: str = os.getenv("APP_ENV", "development")
    backend_port: int = int(os.getenv("BACKEND_PORT", "8000"))
    database_path: Path = _path(os.getenv("DATABASE_PATH", "data/cache.sqlite3"))
    cache_ttl_seconds: int = int(os.getenv("CACHE_TTL_SECONDS", "21600"))
    cors_origins: List[str] = [
        o.strip()
        for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
        if o.strip()
    ]

    # stats.nba.com (via nba_api)
    nba_api_timeout_seconds: float = float(os.getenv("NBA_API_TIMEOUT_SECONDS", "30"))
    nba_api_min_delay_seconds: float = float(os.getenv("NBA_API_MIN_DELAY_SECONDS", "0.6"))
    nba_api_max_retries: int = int(os.getenv("NBA_API_MAX_RETRIES", "3"))


settings = Settings()
