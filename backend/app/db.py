"""SQLite-backed key/value cache with per-entry expiry.

Later sections use this to avoid re-fetching player and game data.
"""
import json
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, Optional

from .config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS cache (
    key        TEXT PRIMARY KEY,
    value      TEXT NOT NULL,
    expires_at REAL NOT NULL
);
"""


@contextmanager
def connect(path: Optional[Path] = None) -> Iterator[sqlite3.Connection]:
    """Open a connection, commit on success, and always close it."""
    conn = sqlite3.connect(str(path or settings.database_path))
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(path: Optional[Path] = None) -> None:
    """Create the data folder and cache table if they don't exist yet."""
    db_path = path or settings.database_path
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with connect(db_path) as conn:
        conn.executescript(SCHEMA)


def cache_get(key: str) -> Optional[Any]:
    """Return the cached value, or None if missing or expired."""
    with connect() as conn:
        row = conn.execute(
            "SELECT value, expires_at FROM cache WHERE key = ?", (key,)
        ).fetchone()
        if row is None:
            return None
        if row[1] < time.time():
            conn.execute("DELETE FROM cache WHERE key = ?", (key,))
            return None
        return json.loads(row[0])


def cache_set(key: str, value: Any, ttl_seconds: Optional[int] = None) -> None:
    """Store any JSON-serialisable value for ttl_seconds (default from .env)."""
    ttl = settings.cache_ttl_seconds if ttl_seconds is None else ttl_seconds
    with connect() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO cache (key, value, expires_at) VALUES (?, ?, ?)",
            (key, json.dumps(value), time.time() + ttl),
        )


def ping() -> bool:
    """True if the database can be opened and queried."""
    try:
        with connect() as conn:
            conn.execute("SELECT 1")
        return True
    except sqlite3.Error:
        return False
