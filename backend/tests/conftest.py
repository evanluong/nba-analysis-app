"""Shared test setup. pytest runs the fixtures marked autouse before every test."""
import pytest
import requests

from app import db
from app.config import settings
from app.sources import nba_stats
from app.sources.throttle import Throttle


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch, request):
    # Each test gets its own empty database in a temporary folder.
    monkeypatch.setattr(settings, "database_path", tmp_path / "test.sqlite3")
    db.init_db()

    if request.node.get_closest_marker("live"):
        yield  # live tests are allowed to use the internet, with real delays
        return

    # No waiting between requests or before retries: tests should be instant.
    monkeypatch.setattr(nba_stats, "_throttle", Throttle(0))
    monkeypatch.setattr(nba_stats, "_sleep", lambda seconds: None)

    # Block the internet: a test that accidentally calls stats.nba.com fails loudly.
    def no_network(*args, **kwargs):
        raise RuntimeError("Tests must not use the network. Use tests/fakes.py instead.")

    monkeypatch.setattr(requests.Session, "request", no_network)
    yield
