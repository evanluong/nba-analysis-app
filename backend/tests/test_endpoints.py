"""Every endpoint, called the way the frontend will call it."""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.seasons import current_season, previous_season
from tests.fakes import LAKERS, LEBRON, FakeNBA


@pytest.fixture
def nba(monkeypatch):
    return FakeNBA(monkeypatch)


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_schedule(client, nba):
    res = client.get("/api/schedule", params={"date": "2026-12-19"})
    assert res.status_code == 200
    body = res.json()
    assert len(body["data"]) == 2
    assert body["meta"]["source"] == "nba_api"
    assert nba.calls == [("fetch_schedule", ("2026-12-19",))]


def test_schedule_rejects_bad_date(client, nba):
    assert client.get("/api/schedule", params={"date": "19-12-2026"}).status_code == 422


def test_list_teams(client):
    teams = client.get("/api/teams").json()["data"]
    assert len(teams) == 30
    assert {"team_id": LAKERS, "abbreviation": "LAL", "name": "Los Angeles Lakers", "city": "Los Angeles"} in teams


def test_roster(client, nba):
    res = client.get(f"/api/teams/{LAKERS}/roster", params={"season": "2026-27"})
    assert res.status_code == 200
    assert res.json()["data"][0]["name"] == "Adou Thiero"


def test_roster_unknown_team_is_404(client, nba):
    assert client.get("/api/teams/123/roster").status_code == 404


def test_bad_season_is_400(client, nba):
    res = client.get(f"/api/teams/{LAKERS}/roster", params={"season": "2026"})
    assert res.status_code == 400
    assert "2026-27" in res.json()["detail"]


def test_team_advanced(client, nba):
    body = client.get("/api/teams/advanced", params={"team_id": LAKERS}).json()
    assert body["data"][0]["four_factors"]["offense"]["efg_pct"] == 0.561


def test_player_search(client):
    names = [p["name"] for p in client.get("/api/players", params={"search": "curry", "include_inactive": True}).json()["data"]]
    assert "Stephen Curry" in names


def test_player_search_needs_two_letters(client):
    assert client.get("/api/players", params={"search": "a"}).status_code == 422


def test_game_logs_default_to_this_season_and_last(client, nba):
    body = client.get(f"/api/players/{LEBRON}/gamelogs").json()
    this_season = current_season()
    assert [s["season"] for s in body["data"]["seasons"]] == [this_season, previous_season(this_season)]


def test_game_logs_season_limits(client, nba):
    too_many = "2026-27,2025-26,2024-25,2023-24,2022-23"
    assert client.get(f"/api/players/{LEBRON}/gamelogs", params={"seasons": too_many}).status_code == 400
    assert client.get(f"/api/players/{LEBRON}/gamelogs", params={"seasons": "bad"}).status_code == 400


def test_503_when_source_down_and_nothing_cached(client, nba):
    nba.failing = True
    res = client.get(f"/api/teams/{LAKERS}/roster")
    assert res.status_code == 503
    assert "fake outage" in res.json()["detail"]


def test_injuries(client):
    body = client.get("/api/injuries").json()
    assert body == {"data": [], "meta": {"available": False, "reason": "No injury data source is configured yet."}}
