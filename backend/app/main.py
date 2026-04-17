"""
FastAPI application entrypoint.

Run locally:
    uvicorn app.main:app --reload

OpenAPI docs:
    http://localhost:8000/docs
"""
from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import recommend


def create_app() -> FastAPI:
    settings = get_settings()

    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    )

    app = FastAPI(
        title="Cash Flow Advisor API",
        description=(
            "Decision intelligence API for micro-SMEs. "
            "Powered by Z.AI GLM as the core reasoning engine."
        ),
        version="0.1.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(recommend.router)

    @app.get("/", tags=["meta"])
    def root() -> dict[str, str]:
        return {
            "name": "cashflow-advisor",
            "domain": "UMHackathon 2026 · Domain 2",
            "docs": "/docs",
        }

    return app


app = create_app()
