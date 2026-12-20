"""Rate limiting, retries, and how nba_stats._call reacts to each kind of failure."""
import pytest
import requests

from app.config import settings
from app.sources import nba_stats
from app.sources.throttle import SourceError, TemporaryError, Throttle, with_retries


class FakeClock:
    """A pretend clock: time only moves when something 'sleeps'."""

    def __init__(self):
        self.now = 100.0
        self.sleeps = []

    def time(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(round(seconds, 3))
        self.now += seconds


# --- Throttle -------------------------------------------------------------- #
def test_throttle_spaces_out_back_to_back_calls():
    clock = FakeClock()
    throttle = Throttle(0.6, clock=clock.time, sleep=clock.sleep)
    throttle.wait()  # first call goes straight away
    throttle.wait()  # second has to wait 0.6s
    throttle.wait()
    assert clock.sleeps == [0.6, 0.6]


def test_throttle_does_not_wait_if_enough_time_passed():
    clock = FakeClock()
    throttle = Throttle(0.6, clock=clock.time, sleep=clock.sleep)
    throttle.wait()
    clock.now += 5
    throttle.wait()
    assert clock.sleeps == []


# --- with_retries ---------------------------------------------------------- #
def flaky(failures, error=TemporaryError):
    """A function that fails `failures` times, then returns 'ok'."""
    state = {"calls": 0}

    def attempt():
        state["calls"] += 1
        if state["calls"] <= failures:
            raise error("boom")
        return "ok"

    return attempt, state


def test_retries_until_success_with_growing_waits():
    clock = FakeClock()
    attempt, state = flaky(2)
    assert with_retries(attempt, retries=3, sleep=clock.sleep) == "ok"
    assert state["calls"] == 3
    assert clock.sleeps == [1.0, 2.0]  # exponential backoff


def test_gives_up_after_max_retries():
    clock = FakeClock()
    attempt, state = flaky(10)
    with pytest.raises(TemporaryError):
        with_retries(attempt, retries=3, sleep=clock.sleep)
    assert state["calls"] == 4  # 1 try + 3 retries
    assert clock.sleeps == [1.0, 2.0, 4.0]


def test_permanent_errors_are_not_retried():
    attempt, state = flaky(1, error=SourceError)
    with pytest.raises(SourceError):
        with_retries(attempt, retries=3, sleep=lambda s: None)
    assert state["calls"] == 1


# --- nba_stats._call ------------------------------------------------------- #
class FakeResponse:
    def __init__(self, status, valid=True):
        self._status_code = status
        self._valid = valid

    def valid_json(self):
        return self._valid


def fake_endpoint(*outcomes):
    """Build a pretend nba_api endpoint class. Each request uses the next outcome:
    an exception to raise, or an HTTP status code (optionally with valid=False)."""
    queue = list(outcomes)

    class Endpoint:
        requests_made = 0

        def __init__(self, **params):
            self.params = params

        def get_request(self):
            Endpoint.requests_made += 1
            outcome = queue.pop(0)
            if isinstance(outcome, Exception):
                raise outcome
            status, valid = outcome if isinstance(outcome, tuple) else (outcome, True)
            self.nba_response = FakeResponse(status, valid)

    return Endpoint


@pytest.fixture
def two_retries(monkeypatch):
    monkeypatch.setattr(settings, "nba_api_max_retries", 2)


def test_call_passes_timeout_and_returns_endpoint(two_retries):
    endpoint = nba_stats._call(fake_endpoint(200), team_id=1)
    assert endpoint.params["timeout"] == settings.nba_api_timeout_seconds
    assert endpoint.params["team_id"] == 1


def test_call_retries_after_rate_limit(two_retries):
    Endpoint = fake_endpoint(429, 200)
    nba_stats._call(Endpoint)
    assert Endpoint.requests_made == 2


def test_call_turns_timeouts_into_temporary_errors(two_retries):
    Endpoint = fake_endpoint(*[requests.ReadTimeout("slow")] * 3)
    with pytest.raises(TemporaryError, match="did not answer"):
        nba_stats._call(Endpoint)
    assert Endpoint.requests_made == 3


def test_call_retries_server_errors_and_bad_json(two_retries):
    Endpoint = fake_endpoint(503, (200, False), 200)
    nba_stats._call(Endpoint)
    assert Endpoint.requests_made == 3


def test_call_does_not_retry_client_errors(two_retries):
    Endpoint = fake_endpoint(400)
    with pytest.raises(SourceError) as error:
        nba_stats._call(Endpoint)
    assert not isinstance(error.value, TemporaryError)
    assert Endpoint.requests_made == 1
