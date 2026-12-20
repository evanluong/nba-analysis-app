from fastapi import APIRouter

from ..services import injuries

router = APIRouter(tags=["injuries"])


@router.get("/injuries")
def get_injuries() -> dict:
    """Injury status. Not available yet: returns an empty list with the reason."""
    return injuries.get_injuries()._asdict()
