"""FastAPI application entrypoint, middleware, and lifecycle handlers."""

from __future__ import annotations

import logging
import time
import uuid
from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.api.deployments import router as deployments_router
from app.api.health import router as health_router
from app.config import Settings, get_settings
from app.database import create_tables, dispose_db, init_db
from app.logging_config import configure_logging, request_id_ctx
from app.schemas import ErrorResponse

logger = logging.getLogger(__name__)


def create_app(settings_override: Settings | None = None) -> FastAPI:
    """Application factory creating a configured FastAPI instance."""
    resolved_settings = settings_override or get_settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncGenerator[None, None]:
        configure_logging(resolved_settings)
        application.state.start_time = time.monotonic()
        init_db(resolved_settings)
        try:
            create_tables()
            logger.info(
                "CloudDeploy startup complete",
                extra={"database_backend": resolved_settings.database_backend},
            )
        except Exception as exc:
            # Allow container liveness (/health) to start while /ready reports 503
            # until RDS finishes booting or network ACLs stabilize.
            logger.warning(
                "Database table initialization deferred",
                extra={"error_type": type(exc).__name__},
            )
        yield
        logger.info("CloudDeploy shutdown initiated")
        dispose_db()

    application = FastAPI(
        title=resolved_settings.app_name,
        version=resolved_settings.app_version,
        description=(
            "Production-ready FastAPI service deployed on AWS ECS Fargate behind an "
            "Application Load Balancer with Amazon RDS PostgreSQL and Terraform IaC."
        ),
        lifespan=lifespan,
    )

    if settings_override is not None:
        application.dependency_overrides[get_settings] = lambda: settings_override

    @application.middleware("http")
    async def request_context_middleware(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        token = request_id_ctx.set(req_id)
        started = time.perf_counter()
        try:
            response = await call_next(request)
        finally:
            elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
            request_id_ctx.reset(token)

        response.headers["X-Request-ID"] = req_id
        response.headers["X-Process-Time-Ms"] = str(elapsed_ms)

        log_level = logging.DEBUG if request.url.path == "/health" else logging.INFO
        logger.log(
            log_level,
            "HTTP request processed",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": elapsed_ms,
                "request_id": req_id,
            },
        )
        return response

    @application.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
        req_id = request_id_ctx.get()
        payload = ErrorResponse(
            error="http_error",
            detail=str(exc.detail),
            request_id=req_id,
        )
        return JSONResponse(status_code=exc.status_code, content=payload.model_dump())

    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        req_id = request_id_ctx.get()
        errors: list[dict[str, object]] = [
            {
                "loc": [str(part) for part in err.get("loc", ())],
                "msg": str(err.get("msg", "Invalid value")),
                "type": str(err.get("type", "validation_error")),
            }
            for err in exc.errors()
        ]
        payload = ErrorResponse(
            error="validation_error",
            detail=errors,
            request_id=req_id,
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=payload.model_dump(),
        )

    @application.exception_handler(SQLAlchemyError)
    async def database_exception_handler(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        req_id = request_id_ctx.get()
        logger.error("Database operation failed", extra={"error_type": type(exc).__name__})
        payload = ErrorResponse(
            error="database_error",
            detail="A database error occurred while processing the request.",
            request_id=req_id,
        )
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload.model_dump(),
        )

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        req_id = request_id_ctx.get()
        logger.exception("Unhandled server exception", extra={"error_type": type(exc).__name__})
        payload = ErrorResponse(
            error="internal_server_error",
            detail="An unexpected error occurred.",
            request_id=req_id,
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=payload.model_dump(),
        )

    application.include_router(health_router)
    application.include_router(deployments_router)
    return application


app = create_app()
