"""Root metadata, liveness (/health), and readiness (/ready) endpoints."""

from __future__ import annotations

import time
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse

from app.config import Settings, get_settings
from app.database import check_database_health
from app.schemas import AppInfoResponse, DatabaseStatus, HealthResponse, ReadyResponse

router = APIRouter(tags=["Health & Metadata"])


@router.get("/", response_model=AppInfoResponse, summary="Service metadata")
def root_info(settings: Settings = Depends(get_settings)) -> AppInfoResponse:
    """Return service identification and discoverable operational endpoints."""
    return AppInfoResponse(
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        git_sha=settings.git_sha,
        status="running",
        docs_url="/docs",
        health_url="/health",
        ready_url="/ready",
        timestamp=datetime.now(UTC),
    )


@router.get("/health", response_model=HealthResponse, summary="Liveness probe")
def health_check(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> HealthResponse:
    """Lightweight liveness check used by ECS container health and ALB target groups."""
    start_time: float = getattr(request.app.state, "start_time", time.monotonic())
    uptime = round(max(0.0, time.monotonic() - start_time), 2)
    return HealthResponse(
        status="healthy",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        uptime_seconds=uptime,
        timestamp=datetime.now(UTC),
    )


@router.get(
    "/ready",
    response_model=ReadyResponse,
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": ReadyResponse}},
    summary="Readiness probe",
)
def readiness_check(settings: Settings = Depends(get_settings)) -> ReadyResponse | JSONResponse:
    """Verify database connectivity before declaring the instance ready for traffic."""
    connected, latency_ms, error = check_database_health()
    db_status = DatabaseStatus(
        connected=connected,
        backend=settings.database_backend,
        latency_ms=latency_ms,
        error=error,
    )
    payload = ReadyResponse(
        status="ready" if connected else "not_ready",
        database=db_status,
        timestamp=datetime.now(UTC),
    )
    if not connected:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload.model_dump(mode="json"),
        )
    return payload
