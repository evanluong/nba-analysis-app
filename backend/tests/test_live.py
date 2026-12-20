"""Checks against the real stats.nba.com. Skipped by `npm test`; run with `npm run test:live`.

These catch the one thing fake data can't: the NBA changing its response format.
"""
from datetime import date

import pytest

from app.seasons import current_season, previous_season
from app.sources import nba_stats

pytestmark = pytest.mark.live

LAKERS = 1610612747
LEBRON = 2544


def test_live_schedule():
    games = nba_stats.fetch_schedule(date(2026, 12, 19).isoformat())
    assert games and {"game_id", "status", "home", "away"} <= games[0].keys()


def test_live_roster():
    assert len(nba_stats.fetch_roster(LAKERS, current_season())) >= 10


def test_live_game_log():
    games = nba_stats.fetch_game_log(LEBRON, previous_season(current_season()))
    assert games and games[0]["pts"] is not None


def test_live_team_advanced():
    teams = nba_stats.fetch_team_advanced(current_season())
    assert len(teams) == 30
    assert teams[0]["four_factors"]["offense"]["efg_pct"] is not None
