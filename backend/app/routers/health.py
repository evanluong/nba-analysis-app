from fastapi import APIRouter

from .. import db
from ..config import settings

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "cache": "ok" if db.ping() else "unavailable",
        "version": settings.app_version,
    }
