from typing import Optional

from ..config import settings
from ..seasons import is_finished
from ..sources import nba_stats
from .cached import DAY, Result, get_or_fetch
from .directory import get_team


def get_team_advanced(season: str, team_id: Optional[int] = None) -> Result:
    """Pace, ratings and Four Factors for every team (or just one if team_id is given)."""
    if team_id is not None:
        get_team(team_id)  # raises UnknownTeam (404)
    result = get_or_fetch(
        key=f"team_advanced:{season}",
        ttl_seconds=30 * DAY if is_finished(season) else settings.cache_ttl_seconds,
        fetch=lambda: nba_stats.fetch_team_advanced(season),
    )
    if team_id is None:
        return result
    return Result([t for t in result.data if t["team_id"] == team_id], result.meta)
