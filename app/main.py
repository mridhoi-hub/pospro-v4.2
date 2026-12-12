# Titik masuk utama aplikasi FastAPI POSPro v4.
# Dijalankan oleh uvicorn app.main:app dan diimpor oleh tests.

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.routers import atur, auth, beli, hutang, kasir, laporan, manual, menu, pages, piutang, rekap, users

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
