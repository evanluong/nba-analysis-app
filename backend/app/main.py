import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import db
from .config import settings
from .routers import health, injuries, players, schedule, teams
from .seasons import InvalidSeason
from .services.cached import DataUnavailable
from .services.directory import UnknownTeam

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once on startup (before `yield`) and once on shutdown (after).
    db.init_db()
    yield


app = FastAPI(title="NBA Stat Analysis API", version=settings.app_version, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (health.router, schedule.router, teams.router, players.router, injuries.router):
    app.include_router(router, prefix="/api")


# Turn our own errors into clear HTTP responses, so routes don't each need try/except.
@app.exception_handler(InvalidSeason)
def invalid_season(request: Request, error: InvalidSeason) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(error)})


@app.exception_handler(UnknownTeam)
def unknown_team(request: Request, error: UnknownTeam) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(error)})


@app.exception_handler(DataUnavailable)
def data_unavailable(request: Request, error: DataUnavailable) -> JSONResponse:
    return JSONResponse(
        status_code=503,
        content={"detail": f"Data source unavailable and nothing cached yet: {error}"},
    )
