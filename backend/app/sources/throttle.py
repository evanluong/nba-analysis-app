"""Rate limiting and retries for outside data sources.

- Throttle: makes sure requests are spaced at least N seconds apart.
- with_retries: tries again after a temporary failure, waiting longer each time.
"""
import logging
import threading
import time
from typing import Callable, TypeVar

log = logging.getLogger(__name__)
T = TypeVar("T")


class SourceError(Exception):
    """A data source failed in a way that retrying won't fix (e.g. HTTP 400)."""


class TemporaryError(SourceError):
    """A failure that might work if we try again: timeout, network blip, HTTP 429/5xx."""


class Throttle:
    """Space calls out so we never send more than one request per `min_interval` seconds.

    FastAPI can handle several requests at once (on different threads), so a lock
    makes sure only one thread at a time checks and updates the timer.
    """

    def __init__(
        self,
        min_interval: float,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self.min_interval = min_interval
        self._clock = clock
        self._sleep = sleep
        self._lock = threading.Lock()
        self._next_allowed = 0.0

    def wait(self) -> None:
        with self._lock:
            delay = self._next_allowed - self._clock()
            if delay > 0:
                self._sleep(delay)
            self._next_allowed = self._clock() + self.min_interval


def with_retries(
    attempt: Callable[[], T],
    retries: int,
    base_delay: float = 1.0,
    sleep: Callable[[float], None] = time.sleep,
) -> T:
    """Call `attempt()`; on a TemporaryError wait and try again, up to `retries` more times.

    Waits double each time (1s, 2s, 4s, ...), called "exponential backoff", which
    gives a struggling server more breathing room on each try.
    """
    for attempt_number in range(retries + 1):
        try:
            return attempt()
        except TemporaryError as error:
            if attempt_number == retries:
                raise
            delay = base_delay * (2 ** attempt_number)
            log.warning("Temporary failure (%s); retrying in %.1fs", error, delay)
            sleep(delay)
    raise AssertionError("unreachable")
