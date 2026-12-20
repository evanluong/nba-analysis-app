"""The one rule every service follows:

1. Fresh copy in the cache?   -> use it (no request to the NBA site).
2. Otherwise fetch new data   -> save it in the cache and use it.
3. Fetch failed, old copy?    -> use the old copy, marked "stale".
4. Fetch failed, no copy      -> raise DataUnavailable (the API answers 503).
"""
import logging
import time
from datetime import datetime, timezone
from typing import Any, Callable, Dict, NamedTuple, Optional

from .. import db
from ..sources.throttle import SourceError

log = logging.getLogger(__name__)

HOUR = 60 * 60
DAY = 24 * HOUR


class DataUnavailable(Exception):
    """The data source failed and there's no cached copy to fall back on."""


class Result(NamedTuple):
    data: Any
    meta: Dict[str, Any]


def _iso(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).isoformat(timespec="seconds")


def get_or_fetch(key: str, ttl_seconds: int, fetch: Callable[[], Any]) -> Result:
    entry = db.cache_get_entry(key)
    if entry and entry.is_fresh:
        return Result(entry.value, {"source": "cache", "fetched_at": _iso(entry.fetched_at), "stale": False})

    try:
        value = fetch()
    except SourceError as error:
        if entry is None:
            raise DataUnavailable(str(error)) from error
        log.warning("Serving stale cache for %s: %s", key, error)
        return Result(
            entry.value,
            {
                "source": "cache",
                "fetched_at": _iso(entry.fetched_at),
                "stale": True,
                "warning": f"Could not refresh from stats.nba.com ({error}); showing the last saved copy.",
            },
        )

    db.cache_set(key, value, ttl_seconds)
    return Result(value, {"source": "nba_api", "fetched_at": _iso(time.time()), "stale": False})
