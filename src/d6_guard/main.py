"""GAI-OBSERVE D6 Model Guardian — FastAPI Application Factory.

Monitors AI models for drift, bias, and performance degradation.
"""
from __future__ import annotations

import time
import uuid
from contextlib import asynccontextmanager
from typing import AsyncGenerator

import structlog
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from d6_guard.api.routes import router
from d6_guard.core.config import get_settings
from d6_guard.core.health import health_router
from d6_guard.core.metrics import metrics_router, record_request_latency

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    settings = get_settings()
    logger.info(
        "d6_guard.startup",
        version=settings.app_version,
        environment=settings.environment,
        persona=settings.persona_id,
    )
    yield
    logger.info("d6_guard.shutdown", persona=settings.persona_id)


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="GAI-OBSERVE D6 Model Guardian",
        description="Drift detection, bias audit, and model monitoring service.",
        version=settings.app_version,
        docs_url="/docs" if settings.environment != "production" else None,
        redoc_url="/redoc" if settings.environment != "production" else None,
        openapi_url="/openapi.json" if settings.environment != "production" else None,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_middleware(request: Request, call_next) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = request_id
        start_time = time.perf_counter()
        response = await call_next(request)
        latency = time.perf_counter() - start_time
        response.headers["X-Request-ID"] = request_id
        record_request_latency(request.url.path, request.method, latency)
        logger.info(
            "http.request",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            latency_ms=round(latency * 1000, 3),
        )
        return response

    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
        request_id = getattr(request.state, "request_id", "unknown")
        logger.warning("exception.value_error", request_id=request_id, error=str(exc))
        return JSONResponse(status_code=400, content={"error": "Bad Request", "detail": str(exc), "request_id": request_id})

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        request_id = getattr(request.state, "request_id", "unknown")
        logger.error("exception.unhandled", request_id=request_id, error_type=type(exc).__name__, error=str(exc))
        return JSONResponse(status_code=500, content={"error": "Internal Server Error", "detail": "An unexpected error occurred.", "request_id": request_id})

    app.include_router(health_router, tags=["health"])
    app.include_router(metrics_router, tags=["metrics"])
    app.include_router(router, prefix="/api/v1", tags=["model-guardian"])

    return app


app = create_app()
