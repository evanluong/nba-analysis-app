"""Pretend data and a pretend NBA source, so tests never touch the internet.

The RAW_* samples copy the exact shape stats.nba.com returns (trimmed to a few
rows), so the parse_* functions are tested against realistic input.
"""
from typing import Any, List, Tuple

from app.sources import nba_stats
from app.sources.throttle import TemporaryError

LAKERS = 1610612747
HAWKS = 1610612737
LEBRON = 2544

RAW_SCHEDULE = {
    "meta": {"version": 1},
    "scoreboard": {
        "gameDate": "2026-12-19",
        "games": [
            {
                "gameId": "0022600396",
                "gameStatus": 3,
                "gameStatusText": "Final/OT ",
                "period": 5,
                "gameTimeUTC": "2026-12-19T23:00:00Z",
                "homeTeam": {"teamId": 1610612766, "teamName": "Hornets", "teamCity": "Charlotte",
                             "teamTricode": "CHA", "wins": 12, "losses": 15, "score": 118},
                "awayTeam": {"teamId": 1610612757, "teamName": "Trail Blazers", "teamCity": "Portland",
                             "teamTricode": "POR", "wins": 10, "losses": 17, "score": 121},
            },
            {
                "gameId": "0022600400",
                "gameStatus": 1,
                "gameStatusText": "10:30 pm ET",
                "period": 0,
                "gameTimeUTC": "2026-12-20T03:30:00Z",
                "homeTeam": {"teamId": LAKERS, "teamName": "Lakers", "teamCity": "Los Angeles",
                             "teamTricode": "LAL", "wins": 15, "losses": 12, "score": 0},
                "awayTeam": {"teamId": HAWKS, "teamName": "Hawks", "teamCity": "Atlanta",
                             "teamTricode": "ATL", "wins": 17, "losses": 10, "score": 0},
            },
        ],
    },
}

RAW_ROSTER = {
    "CommonTeamRoster": [
        {"TeamID": LAKERS, "SEASON": "2026", "PLAYER": "Adou Thiero", "NUM": "1", "POSITION": "G",
         "HEIGHT": "6-7", "WEIGHT": "220", "AGE": 22.0, "EXP": "1", "SCHOOL": "Arkansas", "PLAYER_ID": 1642876},
        {"TeamID": LAKERS, "SEASON": "2026", "PLAYER": "Jaden Hardy", "NUM": "7", "POSITION": "G",
         "HEIGHT": "6-3", "WEIGHT": "198", "AGE": 24.0, "EXP": "4", "SCHOOL": "", "PLAYER_ID": 1630702},
    ],
    "Coaches": [],
}

RAW_GAME_LOG = {
    "PlayerGameLog": [
        {"Game_ID": "0022600382", "GAME_DATE": "Dec 17, 2026", "MATCHUP": "PHI vs. DAL", "WL": "W", "MIN": 38,
         "FGM": 7, "FGA": 11, "FG3M": 3, "FG3A": 4, "FTM": 4, "FTA": 5, "OREB": 0, "DREB": 7, "REB": 7,
         "AST": 6, "STL": 1, "BLK": 1, "TOV": 2, "PF": 1, "PTS": 21, "PLUS_MINUS": 18},
        {"Game_ID": "0022600370", "GAME_DATE": "Dec 15, 2026", "MATCHUP": "PHI @ BOS", "WL": "L", "MIN": "37:42",
         "FGM": 9, "FGA": 20, "FG3M": 2, "FG3A": 7, "FTM": 5, "FTA": 6, "OREB": 1, "DREB": 6, "REB": 7,
         "AST": 9, "STL": 0, "BLK": 0, "TOV": 4, "PF": 2, "PTS": 25, "PLUS_MINUS": -6},
    ]
}

RAW_ADVANCED = {
    "LeagueDashTeamStats": [
        {"TEAM_ID": HAWKS, "TEAM_NAME": "Atlanta Hawks", "GP": 27, "W": 17, "L": 10, "OFF_RATING": 111.9,
         "DEF_RATING": 109.7, "NET_RATING": 2.3, "TS_PCT": 0.555, "PACE": 101.28},
        {"TEAM_ID": LAKERS, "TEAM_NAME": "Los Angeles Lakers", "GP": 27, "W": 15, "L": 12, "OFF_RATING": 114.0,
         "DEF_RATING": 113.1, "NET_RATING": 0.9, "TS_PCT": 0.589, "PACE": 98.4},
    ]
}

RAW_FOUR_FACTORS = {
    "LeagueDashTeamStats": [
        {"TEAM_ID": HAWKS, "EFG_PCT": 0.522, "FTA_RATE": 0.225, "TM_TOV_PCT": 0.146, "OREB_PCT": 0.326,
         "OPP_EFG_PCT": 0.538, "OPP_FTA_RATE": 0.264, "OPP_TOV_PCT": 0.172, "OPP_OREB_PCT": 0.308},
        {"TEAM_ID": LAKERS, "EFG_PCT": 0.561, "FTA_RATE": 0.281, "TM_TOV_PCT": 0.139, "OREB_PCT": 0.251,
         "OPP_EFG_PCT": 0.547, "OPP_FTA_RATE": 0.240, "OPP_TOV_PCT": 0.151, "OPP_OREB_PCT": 0.290},
    ]
}


class FakeNBA:
    """Stands in for app.sources.nba_stats. Records every call; set .failing = True to simulate an outage."""

    def __init__(self, monkeypatch):
        self.calls: List[Tuple[str, Tuple[Any, ...]]] = []
        self.failing = False
        responses = {
            "fetch_schedule": nba_stats.parse_schedule(RAW_SCHEDULE),
            "fetch_roster": nba_stats.parse_roster(RAW_ROSTER),
            "fetch_game_log": nba_stats.parse_game_log(RAW_GAME_LOG),
            "fetch_team_advanced": nba_stats.parse_team_advanced(RAW_ADVANCED, RAW_FOUR_FACTORS),
        }
        for name, data in responses.items():
            monkeypatch.setattr(nba_stats, name, self._fake(name, data))

    def _fake(self, name: str, data: Any):
        def fake(*args: Any) -> Any:
            self.calls.append((name, args))
            if self.failing:
                raise TemporaryError("fake outage")
            return data

        return fake

    def count(self, name: str) -> int:
        return sum(1 for called, _ in self.calls if called == name)
