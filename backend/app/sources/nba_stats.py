"""Main data source: stats.nba.com, through the nba_api package.

Each `fetch_*` function makes the request(s) and hands the raw response to a
matching `parse_*` function, which turns it into clean, simple dictionaries.
Keeping parsing separate means tests can check it with saved sample data,
without using the internet.
"""
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

import requests
from nba_api.stats.endpoints import (
    commonteamroster,
    leaguedashteamstats,
    playergamelog,
    scoreboardv3,
)

from ..config import settings
from .throttle import SourceError, TemporaryError, Throttle, with_retries

# One shared throttle: every request to stats.nba.com waits its turn.
_throttle = Throttle(settings.nba_api_min_delay_seconds)
_sleep = time.sleep  # replaced in tests so they don't actually wait


# --------------------------------------------------------------------------- #
# Making requests safely
# --------------------------------------------------------------------------- #
def _call(endpoint_class: Any, **params: Any) -> Any:
    """Request one nba_api endpoint with throttling, a timeout and retries.

    nba_api doesn't raise an error for "too many requests" (HTTP 429) or server
    errors, so we check the status code and the response ourselves.
    """
    timeout = settings.nba_api_timeout_seconds

    def attempt() -> Any:
        _throttle.wait()
        endpoint = endpoint_class(**params, timeout=timeout, get_request=False)
        parse_error: Optional[Exception] = None
        try:
            endpoint.get_request()
        except requests.Timeout as error:
            raise TemporaryError(f"stats.nba.com did not answer within {timeout}s") from error
        except requests.RequestException as error:
            raise TemporaryError(f"network error: {error}") from error
        except (ValueError, KeyError, TypeError) as error:
            parse_error = error  # bad body: check the status code below first

        response = getattr(endpoint, "nba_response", None)
        status = getattr(response, "_status_code", None)  # nba_api has no public getter
        if status == 429 or (status is not None and status >= 500):
            raise TemporaryError(f"stats.nba.com returned HTTP {status}")
        if status is not None and status >= 400:
            raise SourceError(f"stats.nba.com rejected the request (HTTP {status})")
        if parse_error is not None or response is None or not response.valid_json():
            raise TemporaryError("stats.nba.com sent back an unreadable response")
        return endpoint

    return with_retries(attempt, retries=settings.nba_api_max_retries, sleep=_sleep)


# --------------------------------------------------------------------------- #
# Schedule (one day's games)
# --------------------------------------------------------------------------- #
_GAME_STATUS = {1: "scheduled", 2: "live", 3: "final"}


def fetch_schedule(day: str) -> List[Dict[str, Any]]:
    endpoint = _call(scoreboardv3.ScoreboardV3, game_date=day)
    return parse_schedule(endpoint.nba_response.get_dict())


def parse_schedule(raw: Dict[str, Any]) -> List[Dict[str, Any]]:
    def team(t: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "team_id": t["teamId"],
            "abbreviation": t["teamTricode"],
            "name": f'{t["teamCity"]} {t["teamName"]}',
            "wins": t.get("wins"),
            "losses": t.get("losses"),
            "score": t.get("score"),
        }

    return [
        {
            "game_id": g["gameId"],
            "status": _GAME_STATUS.get(g["gameStatus"], "unknown"),
            "status_text": g["gameStatusText"].strip(),
            "start_time_utc": g["gameTimeUTC"],
            "period": g.get("period"),
            "home": team(g["homeTeam"]),
            "away": team(g["awayTeam"]),
        }
        for g in raw["scoreboard"]["games"]
    ]


# --------------------------------------------------------------------------- #
# Team roster
# --------------------------------------------------------------------------- #
def fetch_roster(team_id: int, season: str) -> List[Dict[str, Any]]:
    endpoint = _call(commonteamroster.CommonTeamRoster, team_id=team_id, season=season)
    return parse_roster(endpoint.nba_response.get_normalized_dict())


def parse_roster(raw: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [
        {
            "player_id": p["PLAYER_ID"],
            "name": p["PLAYER"],
            "number": p["NUM"],
            "position": p["POSITION"],
            "height": p["HEIGHT"],
            "weight": p["WEIGHT"],
            "age": p["AGE"],
            "experience": p["EXP"],  # years in the league; "R" = rookie
            "school": p["SCHOOL"],
        }
        for p in raw["CommonTeamRoster"]
    ]


# --------------------------------------------------------------------------- #
# Player game logs
# --------------------------------------------------------------------------- #
def fetch_game_log(player_id: int, season: str) -> List[Dict[str, Any]]:
    endpoint = _call(playergamelog.PlayerGameLog, player_id=player_id, season=season)
    return parse_game_log(endpoint.nba_response.get_normalized_dict())


def _minutes(value: Any) -> Optional[float]:
    """Minutes come as 38 or sometimes "37:42"; return them as a number."""
    if value is None or value == "":
        return None
    if isinstance(value, str) and ":" in value:
        mins, secs = value.split(":")
        return round(int(mins) + int(secs) / 60, 1)
    return float(value)


def parse_game_log(raw: Dict[str, Any]) -> List[Dict[str, Any]]:
    games = []
    for g in raw["PlayerGameLog"]:
        # MATCHUP is "PHI vs. DAL" for a home game, "PHI @ DAL" for an away game.
        matchup = g["MATCHUP"]
        is_home = " vs. " in matchup
        opponent = matchup.split(" vs. " if is_home else " @ ")[-1]
        games.append(
            {
                "game_id": g["Game_ID"],
                "date": datetime.strptime(g["GAME_DATE"], "%b %d, %Y").date().isoformat(),
                "matchup": matchup,
                "opponent": opponent,
                "home": is_home,
                "result": g["WL"],
                "minutes": _minutes(g["MIN"]),
                "pts": g["PTS"],
                "reb": g["REB"],
                "ast": g["AST"],
                "stl": g["STL"],
                "blk": g["BLK"],
                "tov": g["TOV"],
                "fgm": g["FGM"],
                "fga": g["FGA"],
                "fg3m": g["FG3M"],
                "fg3a": g["FG3A"],
                "ftm": g["FTM"],
                "fta": g["FTA"],
                "oreb": g["OREB"],
                "dreb": g["DREB"],
                "pf": g["PF"],
                "plus_minus": g["PLUS_MINUS"],
            }
        )
    return games


# --------------------------------------------------------------------------- #
# Team advanced stats + Four Factors
# --------------------------------------------------------------------------- #
def fetch_team_advanced(season: str) -> List[Dict[str, Any]]:
    """Two requests: 'Advanced' (pace, ratings) and 'Four Factors', joined by team."""
    advanced = _call(
        leaguedashteamstats.LeagueDashTeamStats,
        season=season,
        measure_type_detailed_defense="Advanced",
        per_mode_detailed="PerGame",
    )
    four_factors = _call(
        leaguedashteamstats.LeagueDashTeamStats,
        season=season,
        measure_type_detailed_defense="Four Factors",
        per_mode_detailed="PerGame",
    )
    return parse_team_advanced(
        advanced.nba_response.get_normalized_dict(),
        four_factors.nba_response.get_normalized_dict(),
    )


def parse_team_advanced(advanced_raw: Dict[str, Any], four_factors_raw: Dict[str, Any]) -> List[Dict[str, Any]]:
    factors_by_team = {row["TEAM_ID"]: row for row in four_factors_raw["LeagueDashTeamStats"]}
    teams = []
    for row in advanced_raw["LeagueDashTeamStats"]:
        ff = factors_by_team.get(row["TEAM_ID"], {})
        teams.append(
            {
                "team_id": row["TEAM_ID"],
                "team_name": row["TEAM_NAME"],
                "games_played": row["GP"],
                "wins": row["W"],
                "losses": row["L"],
                "pace": row["PACE"],  # possessions per 48 minutes
                "off_rating": row["OFF_RATING"],  # points scored per 100 possessions
                "def_rating": row["DEF_RATING"],  # points allowed per 100 possessions
                "net_rating": row["NET_RATING"],  # off_rating - def_rating
                "true_shooting_pct": row["TS_PCT"],
                "four_factors": {
                    "offense": {
                        "efg_pct": ff.get("EFG_PCT"),  # shooting, with 3s worth 1.5x
                        "tov_pct": ff.get("TM_TOV_PCT"),  # turnovers per possession
                        "oreb_pct": ff.get("OREB_PCT"),  # share of own misses rebounded
                        "fta_rate": ff.get("FTA_RATE"),  # free throws attempted per shot
                    },
                    "defense": {
                        "opp_efg_pct": ff.get("OPP_EFG_PCT"),
                        "opp_tov_pct": ff.get("OPP_TOV_PCT"),
                        "opp_oreb_pct": ff.get("OPP_OREB_PCT"),
                        "opp_fta_rate": ff.get("OPP_FTA_RATE"),
                    },
                },
            }
        )
    return teams
