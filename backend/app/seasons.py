"""NBA season names and dates.

The NBA names a season after the two years it spans: the season that starts in
October 2026 and ends in June 2027 is "2026-27".
"""
import re
from datetime import date, datetime
from typing import Optional
from zoneinfo import ZoneInfo

# NBA schedules use US Eastern time, so "today" means today in New York.
NBA_TIMEZONE = ZoneInfo("America/New_York")
SEASON_START_MONTH = 10  # regular season starts in October

_SEASON_PATTERN = re.compile(r"^(\d{4})-(\d{2})$")


class InvalidSeason(ValueError):
    """Raised when a season string isn't in the form YYYY-YY, e.g. 2026-27."""


def nba_today() -> date:
    return datetime.now(NBA_TIMEZONE).date()


def _format(start_year: int) -> str:
    return f"{start_year}-{(start_year + 1) % 100:02d}"


def season_for(day: date) -> str:
    """The season a date belongs to (July-September counts as the season just ended)."""
    start_year = day.year if day.month >= SEASON_START_MONTH else day.year - 1
    return _format(start_year)


def current_season(today: Optional[date] = None) -> str:
    return season_for(today or nba_today())


def previous_season(season: str) -> str:
    return _format(start_year(season) - 1)


def start_year(season: str) -> int:
    return int(validate_season(season)[:4])


def validate_season(season: str) -> str:
    """Return the season unchanged if it looks like "2026-27", else raise InvalidSeason."""
    match = _SEASON_PATTERN.match(season)
    if not match or (int(match.group(1)) + 1) % 100 != int(match.group(2)):
        raise InvalidSeason(f"Season must look like '2026-27', got '{season}'.")
    return season


def is_finished(season: str, today: Optional[date] = None) -> bool:
    """True for seasons before the current one: their data will never change."""
    return start_year(season) < start_year(current_season(today))
