"""Team and player look-ups that need no internet.

nba_api ships with a built-in list of every team and player, so these are
instant. (The player list is only as new as the installed nba_api version, so
a brand-new rookie may be missing until nba_api is updated.)
"""
import re
from typing import Any, Dict, List

from nba_api.stats.static import players, teams


class UnknownTeam(LookupError):
    """No NBA team has this id."""


def list_teams() -> List[Dict[str, Any]]:
    return sorted(
        (
            {
                "team_id": t["id"],
                "abbreviation": t["abbreviation"],
                "name": t["full_name"],
                "city": t["city"],
            }
            for t in teams.get_teams()
        ),
        key=lambda t: t["name"],
    )


def get_team(team_id: int) -> Dict[str, Any]:
    for team in list_teams():
        if team["team_id"] == team_id:
            return team
    raise UnknownTeam(f"No NBA team with id {team_id}. See GET /api/teams for valid ids.")


def search_players(query: str, active_only: bool = True, limit: int = 25) -> List[Dict[str, Any]]:
    # re.escape stops characters like "." or "(" in a name being treated as regex rules.
    matches = players.find_players_by_full_name(re.escape(query))
    if active_only:
        matches = [p for p in matches if p["is_active"]]
    return [
        {"player_id": p["id"], "name": p["full_name"], "is_active": p["is_active"]}
        for p in matches[:limit]
    ]
