"""Entry point for the simple-ical-server FastAPI application.

This module creates the FastAPI application instance and registers the API
router that handles calendar listing and iCal file serving.
"""

from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI

from src.routes import router
from src.settings import settings

log = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("app_started", data_dir=str(settings.data_dir), timezone=settings.tz)
    yield


app = FastAPI(
    title="Simple iCal Server",
    description="A simple iCal server for serving calendar files.",
    lifespan=lifespan,
)

app.include_router(router)
