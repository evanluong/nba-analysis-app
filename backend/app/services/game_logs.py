from typing import List

from ..seasons import is_finished
from ..sources import nba_stats
from .cached import DAY, HOUR, Result, get_or_fetch


def get_game_log(player_id: int, season: str) -> Result:
    return get_or_fetch(
        key=f"gamelog:{player_id}:{season}",
        # A new game can be added any night during the season.
        ttl_seconds=30 * DAY if is_finished(season) else 3 * HOUR,
        fetch=lambda: nba_stats.fetch_game_log(player_id, season),
    )


def get_game_logs(player_id: int, seasons: List[str]) -> Result:
    """Game logs for several seasons, newest season first."""
    results = {season: get_game_log(player_id, season) for season in seasons}
    return Result(
        data={
            "player_id": player_id,
            "seasons": [{"season": s, "games": r.data} for s, r in results.items()],
        },
        meta={
            "stale": any(r.meta["stale"] for r in results.values()),
            "by_season": {s: r.meta for s, r in results.items()},
        },
    )
