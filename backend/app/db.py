"""SQLite-backed key/value cache with per-entry expiry.

Expired entries are kept (not deleted) so that if the NBA site is down we can
still serve the last copy we had, clearly marked as stale.
"""
import json
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, NamedTuple, Optional

from .config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS cache (
    key        TEXT PRIMARY KEY,
    value      TEXT NOT NULL,
    expires_at REAL NOT NULL,
    fetched_at REAL NOT NULL DEFAULT 0
);
"""


class CacheEntry(NamedTuple):
    value: Any
    fetched_at: float  # when we saved it (Unix seconds)
    expires_at: float  # when it stops being fresh

    @property
    def is_fresh(self) -> bool:
        return self.expires_at > time.time()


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
        # Section 1 created the table without fetched_at: add it if missing.
        columns = [row[1] for row in conn.execute("PRAGMA table_info(cache)")]
        if "fetched_at" not in columns:
            conn.execute("ALTER TABLE cache ADD COLUMN fetched_at REAL NOT NULL DEFAULT 0")


def cache_get_entry(key: str) -> Optional[CacheEntry]:
    """Return the stored entry (fresh or expired), or None if we never saved it."""
    with connect() as conn:
        row = conn.execute(
            "SELECT value, fetched_at, expires_at FROM cache WHERE key = ?", (key,)
        ).fetchone()
    if row is None:
        return None
    return CacheEntry(value=json.loads(row[0]), fetched_at=row[1], expires_at=row[2])


def cache_get(key: str) -> Optional[Any]:
    """Return the cached value if it's still fresh, else None."""
    entry = cache_get_entry(key)
    return entry.value if entry and entry.is_fresh else None


def cache_set(key: str, value: Any, ttl_seconds: Optional[int] = None) -> None:
    """Store any JSON-serialisable value for ttl_seconds (default from .env)."""
    ttl = settings.cache_ttl_seconds if ttl_seconds is None else ttl_seconds
    now = time.time()
    with connect() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO cache (key, value, expires_at, fetched_at) VALUES (?, ?, ?, ?)",
            (key, json.dumps(value), now + ttl, now),
        )


def ping() -> bool:
    """True if the database can be opened and queried."""
    try:
        with connect() as conn:
            conn.execute("SELECT 1")
        return True
    except sqlite3.Error:
        return False
