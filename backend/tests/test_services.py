"""Seasons, parsing, and the cache rule (fresh -> fetch -> stale -> unavailable)."""
import sqlite3
from datetime import date

import pytest

from app import db
from app.config import settings
from app.seasons import InvalidSeason, current_season, is_finished, previous_season, season_for, validate_season
from app.services import game_logs, injuries, rosters, schedule, team_stats
from app.services.cached import DataUnavailable
from app.services.directory import UnknownTeam
from app.sources import nba_stats
from tests.fakes import (
    HAWKS, LAKERS, LEBRON, RAW_ADVANCED, RAW_FOUR_FACTORS, RAW_GAME_LOG, RAW_ROSTER, RAW_SCHEDULE, FakeNBA,
)


@pytest.fixture
def nba(monkeypatch):
    return FakeNBA(monkeypatch)


# --- Seasons --------------------------------------------------------------- #
@pytest.mark.parametrize(
    "day, expected",
    [
        (date(2026, 12, 20), "2026-27"),  # mid-season
        (date(2027, 3, 1), "2026-27"),  # same season, next calendar year
        (date(2027, 8, 1), "2026-27"),  # off-season counts as the season just finished
        (date(2027, 10, 1), "2027-28"),  # new season starts in October
        (date(1999, 11, 1), "1999-00"),  # century rollover
    ],
)
def test_season_for(day, expected):
    assert season_for(day) == expected


def test_previous_season_and_finished():
    assert previous_season("2026-27") == "2025-26"
    assert is_finished("2025-26", today=date(2026, 12, 20))
    assert not is_finished("2026-27", today=date(2026, 12, 20))


@pytest.mark.parametrize("bad", ["2026", "2026-28", "26-27", "2026/27", ""])
def test_validate_season_rejects_bad_input(bad):
    with pytest.raises(InvalidSeason):
        validate_season(bad)


# --- Parsing real-shaped responses ---------------------------------------- #
def test_parse_schedule():
    games = nba_stats.parse_schedule(RAW_SCHEDULE)
    assert [g["status"] for g in games] == ["final", "scheduled"]
    assert games[0]["status_text"] == "Final/OT"  # trailing space trimmed
    assert games[0]["away"] == {
        "team_id": 1610612757, "abbreviation": "POR", "name": "Portland Trail Blazers",
        "wins": 10, "losses": 17, "score": 121,
    }


def test_parse_roster():
    players = nba_stats.parse_roster(RAW_ROSTER)
    assert players[0]["name"] == "Adou Thiero"
    assert players[0]["player_id"] == 1642876


def test_parse_game_log_home_away_dates_and_minutes():
    home, away = nba_stats.parse_game_log(RAW_GAME_LOG)
    assert (home["home"], home["opponent"], home["date"]) == (True, "DAL", "2026-12-17")
    assert (away["home"], away["opponent"], away["minutes"]) == (False, "BOS", 37.7)  # "37:42"
    assert home["minutes"] == 38.0


def test_parse_team_advanced_joins_four_factors():
    hawks = nba_stats.parse_team_advanced(RAW_ADVANCED, RAW_FOUR_FACTORS)[0]
    assert (hawks["team_id"], hawks["pace"], hawks["net_rating"]) == (HAWKS, 101.28, 2.3)
    assert hawks["four_factors"]["offense"]["efg_pct"] == 0.522
    assert hawks["four_factors"]["defense"]["opp_tov_pct"] == 0.172


# --- The cache rule -------------------------------------------------------- #
def test_second_request_comes_from_cache(nba):
    first = rosters.get_roster(LAKERS, "2026-27")
    second = rosters.get_roster(LAKERS, "2026-27")
    assert nba.count("fetch_roster") == 1
    assert first.meta["source"] == "nba_api"
    assert second.meta["source"] == "cache"
    assert second.data == first.data


def test_stale_copy_served_when_source_is_down(nba):
    rosters.get_roster(LAKERS, "2026-27")
    db.cache_set(f"roster:{LAKERS}:2026-27", nba_stats.parse_roster(RAW_ROSTER), ttl_seconds=-1)  # expire it
    nba.failing = True
    result = rosters.get_roster(LAKERS, "2026-27")
    assert result.meta["stale"] is True
    assert "fake outage" in result.meta["warning"]
    assert result.data[0]["name"] == "Adou Thiero"


def test_unavailable_when_source_down_and_nothing_cached(nba):
    nba.failing = True
    with pytest.raises(DataUnavailable):
        rosters.get_roster(LAKERS, "2026-27")


def test_unknown_team_never_reaches_the_nba_site(nba):
    with pytest.raises(UnknownTeam):
        rosters.get_roster(123, "2026-27")
    assert nba.calls == []


def test_old_cache_table_gets_fetched_at_column(tmp_path, monkeypatch):
    old_db = tmp_path / "old.sqlite3"
    with sqlite3.connect(old_db) as conn:  # the Section 1 table layout
        conn.execute("CREATE TABLE cache (key TEXT PRIMARY KEY, value TEXT NOT NULL, expires_at REAL NOT NULL)")
    monkeypatch.setattr(settings, "database_path", old_db)
    db.init_db()
    db.cache_set("k", [1, 2])
    assert db.cache_get_entry("k").value == [1, 2]


# --- Each service ---------------------------------------------------------- #
def test_schedule_ttl_depends_on_date():
    today = date(2026, 12, 20)
    assert schedule.ttl_for(date(2026, 12, 1), today) == 30 * 24 * 3600  # long finished
    assert schedule.ttl_for(today, today) == 5 * 60  # games may be live
    assert schedule.ttl_for(date(2026, 12, 25), today) == 6 * 3600  # upcoming


def test_schedule_is_cached_per_date(nba):
    schedule.get_schedule(date(2026, 12, 19))
    schedule.get_schedule(date(2026, 12, 19))
    schedule.get_schedule(date(2026, 12, 18))
    assert nba.count("fetch_schedule") == 2


def test_game_logs_fetch_each_season(nba):
    result = game_logs.get_game_logs(LEBRON, ["2026-27", "2025-26"])
    assert [s["season"] for s in result.data["seasons"]] == ["2026-27", "2025-26"]
    assert ("fetch_game_log", (LEBRON, "2025-26")) in nba.calls
    assert set(result.meta["by_season"]) == {"2026-27", "2025-26"}


def test_team_advanced_can_filter_to_one_team(nba):
    result = team_stats.get_team_advanced("2026-27", team_id=LAKERS)
    assert [t["team_id"] for t in result.data] == [LAKERS]
    team_stats.get_team_advanced("2026-27")  # all teams: same cache entry
    assert nba.count("fetch_team_advanced") == 1


def test_injuries_say_why_they_are_empty():
    result = injuries.get_injuries()
    assert result.data == []
    assert result.meta["available"] is False


def test_current_season_is_a_valid_season():
    assert validate_season(current_season()) == current_season()
