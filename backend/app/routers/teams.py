from typing import Optional

from fastapi import APIRouter, Query

from ..seasons import current_season, validate_season
from ..services import directory, rosters, team_stats

router = APIRouter(prefix="/teams", tags=["teams"])

SEASON_HELP = "Season like 2026-27. Defaults to the current season."


@router.get("")
def list_teams() -> dict:
    """All 30 teams with their ids (no internet needed)."""
    return {"data": directory.list_teams(), "meta": {"source": "nba_api static data"}}


# Declared before "/{team_id}/roster" so "advanced" is never mistaken for a team id.
@router.get("/advanced")
def team_advanced(
    season: Optional[str] = Query(None, description=SEASON_HELP),
    team_id: Optional[int] = Query(None, description="Only return this team."),
) -> dict:
    """Pace, offensive/defensive/net rating and Four Factors for each team."""
    season = validate_season(season or current_season())
    return team_stats.get_team_advanced(season, team_id)._asdict()


@router.get("/{team_id}/roster")
def team_roster(team_id: int, season: Optional[str] = Query(None, description=SEASON_HELP)) -> dict:
    """The players on a team's roster for a season."""
    season = validate_season(season or current_season())
    return rosters.get_roster(team_id, season)._asdict()
