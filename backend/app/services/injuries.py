"""Injury status.

nba_api has no injury data, and no other source is set up yet, so this returns
an empty list that clearly says why. When a source is chosen, only this file
needs to change: the endpoint and its response shape stay the same.
"""
from .cached import Result

NO_SOURCE_REASON = "No injury data source is configured yet."


def get_injuries() -> Result:
    return Result(data=[], meta={"available": False, "reason": NO_SOURCE_REASON})
