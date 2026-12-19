from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import db
from .config import settings
from .routers import health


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

app.include_router(health.router, prefix="/api")
