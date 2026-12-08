"""FastAPI application entry point."""

import logging
import threading
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.config import settings
from app.db import get_reference_session
from app.models import CeilingPrice, Drug, Generic
from app.routers.bills import router as bills_router
from pipeline.ocr.engine import warmup_ocr
from workers.tasks import delete_expired_uploads

_LOGGER = logging.getLogger(__name__)
_CLEANUP_INTERVAL_SECONDS = 15 * 60


def _cleanup_loop(stop_event: threading.Event) -> None:
    while not stop_event.wait(_CLEANUP_INTERVAL_SECONDS):
        try:
            delete_expired_uploads()
        except (SQLAlchemyError, OSError) as exc:
            _LOGGER.warning("Background upload cleanup failed: %s", exc)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    """Warm up OCR engine and run startup/periodic upload cleanup in inline mode."""
    try:
        warmup_ocr()
    except (RuntimeError, MemoryError, OSError, ValueError) as exc:
        _LOGGER.warning("OCR warmup failed: %s", exc)

    stop_event = threading.Event()
    cleanup_thread: threading.Thread | None = None
    if settings.TASK_RUNNER == "inline":
        try:
            delete_expired_uploads()
        except SQLAlchemyError:
            pass
        cleanup_thread = threading.Thread(
            target=_cleanup_loop,
            args=(stop_event,),
            name="billguard-cleanup",
            daemon=True,
        )
        cleanup_thread.start()
    try:
        yield
    finally:
        stop_event.set()
        if cleanup_thread is not None:
            cleanup_thread.join(timeout=1.0)


app = FastAPI(title="BillGuard API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
app.include_router(bills_router)


def _get_reference_versions() -> dict[str, list[str]]:
    versions: dict[str, list[str]] = {
        "drugs": [],
        "ceiling_prices": [],
        "generics": [],
    }
    try:
        with get_reference_session() as session:
            versions["drugs"] = sorted(
                v for v in session.scalars(select(Drug.source_version).distinct()).all() if v
            )
            versions["ceiling_prices"] = sorted(
                v
                for v in session.scalars(select(CeilingPrice.source_version).distinct()).all()
                if v
            )
            versions["generics"] = sorted(
                v for v in session.scalars(select(Generic.source_version).distinct()).all() if v
            )
    except SQLAlchemyError:
        pass
    return versions


@app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False, response_model=None)
def root() -> RedirectResponse | dict[str, str]:
    """Send people who open the API address to the web app (the first allowed CORS origin)."""
    web_url = next((o for o in settings.CORS_ORIGINS if o.startswith(("http://", "https://"))), None)
    if web_url:
        return RedirectResponse(web_url)
    return {"service": "BillGuard API", "health": "/health"}


@app.get("/health")
def health() -> dict[str, Any]:
    """Return service liveness status and loaded reference-data versions."""
    return {
        "status": "ok",
        "task_runner": settings.TASK_RUNNER,
        "reference_data": _get_reference_versions(),
    }
