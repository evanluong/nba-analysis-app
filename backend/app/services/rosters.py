from ..seasons import is_finished
from ..sources import nba_stats
from .cached import DAY, HOUR, Result, get_or_fetch
from .directory import get_team


def get_roster(team_id: int, season: str) -> Result:
    get_team(team_id)  # raises UnknownTeam (404) before we bother the NBA site
    return get_or_fetch(
        key=f"roster:{team_id}:{season}",
        # Rosters change with trades/signings; a past season's roster never does.
        ttl_seconds=30 * DAY if is_finished(season) else 12 * HOUR,
        fetch=lambda: nba_stats.fetch_roster(team_id, season),
    )
