from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from ..seasons import current_season, previous_season, validate_season
from ..services import directory, game_logs

router = APIRouter(prefix="/players", tags=["players"])

MAX_SEASONS = 4


@router.get("")
def search_players(
    search: str = Query(..., min_length=2, description="Part of a player's name, e.g. 'curry'."),
    include_inactive: bool = Query(False, description="Also include retired players."),
) -> dict:
    """Find player ids by name (no internet needed)."""
    matches = directory.search_players(search, active_only=not include_inactive)
    return {"data": matches, "meta": {"source": "nba_api static data", "count": len(matches)}}


@router.get("/{player_id}/gamelogs")
def player_game_logs(
    player_id: int,
    seasons: Optional[str] = Query(
        None, description="Comma-separated, e.g. 2026-27,2025-26. Defaults to this season and last."
    ),
) -> dict:
    """Every regular-season game a player played, for each season asked for."""
    if seasons:
        season_list = [validate_season(s.strip()) for s in seasons.split(",") if s.strip()]
    else:
        this_season = current_season()
        season_list = [this_season, previous_season(this_season)]
    if not 1 <= len(season_list) <= MAX_SEASONS:
        raise HTTPException(400, f"Ask for between 1 and {MAX_SEASONS} seasons.")
    return game_logs.get_game_logs(player_id, season_list)._asdict()
