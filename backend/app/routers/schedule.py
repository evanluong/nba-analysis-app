from datetime import date
from typing import Optional

from fastapi import APIRouter, Query

from ..seasons import nba_today
from ..services import schedule

router = APIRouter(tags=["schedule"])


@router.get("/schedule")
def get_schedule(
    day: Optional[date] = Query(None, alias="date", description="YYYY-MM-DD (US Eastern). Defaults to today."),
) -> dict:
    """Every game on one date, with status and score."""
    return schedule.get_schedule(day or nba_today())._asdict()
