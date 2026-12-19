from fastapi.testclient import TestClient

from app import db
from app.config import settings
from app.main import app


def test_health(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "database_path", tmp_path / "test.sqlite3")
    with TestClient(app) as client:  # `with` runs the startup (lifespan) code
        res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"
    assert res.json()["cache"] == "ok"


def test_cache_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "database_path", tmp_path / "test.sqlite3")
    db.init_db()
    db.cache_set("player:1", {"pts": 25.5})
    assert db.cache_get("player:1") == {"pts": 25.5}
    db.cache_set("stale", 1, ttl_seconds=-1)  # already expired
    assert db.cache_get("stale") is None
