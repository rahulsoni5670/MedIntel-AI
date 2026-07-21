"""
app/main.py
-----------
FastAPI application factory and entry point.

Responsibilities:
- Create and configure the FastAPI application instance.
- Register lifespan events (startup / shutdown).
- Mount all API routers.
- Add global middleware (CORS, logging).
- Expose /health for infrastructure health checks.
"""

from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.api.query import router as query_router
from app.api.upload import router as upload_router
from app.api.chat import router as chat_router
from app.core.config import Settings, get_settings
from app.rag.embedder import _load_model  # warm-up on startup

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Lifespan (replaces deprecated on_event handlers)
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage application startup and shutdown tasks."""
    settings: Settings = get_settings()

    logger.info("=== %s v%s starting up ===", settings.app_name, settings.app_version)
    logger.info("Debug mode  : %s", settings.debug)
    logger.info("Log level   : %s", settings.log_level)
    logger.info("Uploads dir : %s", settings.uploads_dir)
    logger.info("Vector DB   : %s", settings.vector_db_dir)
    logger.info("Embed model : %s on %s", settings.embedding_model_name, settings.embedding_device)

    # Pre-warm the embedding model so the first upload request is not slow.
    logger.info("Pre-loading embedding model…")
    _load_model(settings.embedding_model_name, settings.embedding_device)
    logger.info("Embedding model loaded. Application is ready.")

    yield  # Application runs here

    logger.info("=== %s shutting down ===", settings.app_name)


# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application."""
    settings: Settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "MedIntel AI — AI-powered medical research assistant using RAG. "
            "This API handles document ingestion, semantic search, and "
            "LLM-powered question answering over medical literature."
        ),
        contact={
            "name": "MedIntel AI Team",
            "url": "https://github.com/your-org/medintel-ai",
        },
        license_info={
            "name": "MIT",
            "url": "https://opensource.org/licenses/MIT",
        },
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        debug=settings.debug,
        lifespan=lifespan,
    )

    # ------------------------------------------------------------------
    # Middleware: CORS
    # ------------------------------------------------------------------
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],      # Tighten in production via settings
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ------------------------------------------------------------------
    # Middleware: Request timing logger
    # ------------------------------------------------------------------
    @app.middleware("http")
    async def log_requests(request: Request, call_next) -> Response:  # type: ignore[type-arg]
        start = time.perf_counter()
        response: Response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "%s %s → %d (%.1f ms)",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
        )
        return response

    # ------------------------------------------------------------------
    # Routers
    # ------------------------------------------------------------------
    app.include_router(upload_router)
    app.include_router(query_router)

    print("=== CHAT ROUTES ===")
    print(chat_router.routes)

    app.include_router(chat_router)

    # ------------------------------------------------------------------
    # Health check
    # ------------------------------------------------------------------
    @app.get(
        "/health",
        tags=["System"],
        summary="Health check",
        description="Returns 200 OK when the service is running.",
    )
    async def health_check() -> dict[str, str]:
        settings = get_settings()
        return {
            "status": "ok",
            "app": settings.app_name,
            "version": settings.app_version,
        }

    return app


# ---------------------------------------------------------------------------
# Application instance (imported by Uvicorn)
# ---------------------------------------------------------------------------

app: FastAPI = create_app()
