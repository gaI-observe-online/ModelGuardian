"""D6 Model Guardian — API Dependencies.

Shared FastAPI dependencies for database, cache, and authentication.
"""
from __future__ import annotations
from typing import AsyncGenerator
import structlog
from fastapi import Request
from d6_guard.core.config import get_settings

logger = structlog.get_logger()

async def get_request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "unknown")

async def get_db() -> AsyncGenerator[None, None]:
    yield None
