# Titik masuk utama aplikasi FastAPI POSPro v4.
# Dijalankan oleh uvicorn app.main:app dan diimpor oleh tests.

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.repositories.firestore_metrics import (
    RequestCounters,
    firestore_metrics,
    request_counters,
)
from app.routers import atur, auth, beli, hutang, kasir, laporan, manual, menu, pages, piutang, rekap, users
from app.schemas.auth import SessionUser
from app.services.auth_service import require_admin

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).resolve().parent / "static"


def create_app() -> FastAPI:
    """Bangun instance FastAPI dengan middleware, static files, dan seluruh router."""
    settings = get_settings()
    app = FastAPI(title="POSPro v4", version="4.0.0")

    @app.middleware("http")
    async def monitor_request(request: Request, call_next: Any) -> Any:
        counters = RequestCounters()
        token = request_counters.set(counters)
        started = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            duration_ms = (time.perf_counter() - started) * 1000
            route = request.scope.get("route")
            endpoint = getattr(route, "path", request.url.path)
            firestore_metrics.record_request(
                endpoint, request.method, status_code, duration_ms, counters
            )
            message = (
                "%s %s status=%s reads=%s writes=%s cache_hit=%s "
                "cache_hits=%s cache_misses=%s duration=%.2fms"
            )
            if counters.reads > 100:
                logger.critical(
                    "CRITICAL: Firestore quota risk detected | " + message,
                    request.method, endpoint, status_code, counters.reads,
                    counters.writes, counters.cache_hits > 0,
                    counters.cache_hits, counters.cache_misses, duration_ms,
                )
            elif counters.reads > 50:
                logger.warning(
                    "WARNING: Firestore read overuse detected | " + message,
                    request.method, endpoint, status_code, counters.reads,
                    counters.writes, counters.cache_hits > 0,
                    counters.cache_hits, counters.cache_misses, duration_ms,
                )
            else:
                logger.info(
                    message,
                    request.method, endpoint, status_code, counters.reads,
                    counters.writes, counters.cache_hits > 0,
                    counters.cache_hits, counters.cache_misses, duration_ms,
                )
            request_counters.reset(token)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    app.include_router(pages.router)
    app.include_router(auth.router)
    app.include_router(users.router)
    app.include_router(menu.router)
    app.include_router(kasir.router)
    app.include_router(manual.router)
    app.include_router(beli.router)
    app.include_router(rekap.router)
    app.include_router(hutang.router)
    app.include_router(piutang.router)
    app.include_router(laporan.router)
    app.include_router(atur.router)

    @app.get("/health", tags=["system"])
    def health_check() -> dict[str, str]:
        return {"status": "ok", "tz": settings.tz}

    @app.get("/metrics", tags=["system"])
    def metrics_endpoint(
        _admin: SessionUser = Depends(require_admin),
    ) -> dict[str, Any]:
        return firestore_metrics.snapshot()

    @app.exception_handler(Exception)
    async def tangani_error_umum(request: Request, exc: Exception) -> JSONResponse:
        logger.error("[main] Error tidak tertangani di %s: %s", request.url.path, exc)
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Terjadi kesalahan internal server.",
                "sumber": f"main:{request.url.path}",
            },
        )

    return app


app = create_app()
