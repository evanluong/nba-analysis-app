from datetime import date, timedelta

from ..seasons import nba_today
from ..sources import nba_stats
from .cached import DAY, HOUR, Result, get_or_fetch


def ttl_for(day: date, today: date) -> int:
    """How long a day's schedule stays fresh in the cache."""
    if day < today - timedelta(days=1):
        return 30 * DAY  # finished games: final scores never change
    if day > today:
        return 6 * HOUR  # future games: tip-off times rarely change
    return 5 * 60  # today/yesterday: scores and statuses change during games


def get_schedule(day: date) -> Result:
    return get_or_fetch(
        key=f"schedule:{day.isoformat()}",
        ttl_seconds=ttl_for(day, nba_today()),
        fetch=lambda: nba_stats.fetch_schedule(day.isoformat()),
    )
