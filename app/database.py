"""SQLAlchemy database engine, session lifecycle, and health probes."""

from __future__ import annotations

import logging
import time
from collections.abc import Generator

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def create_db_engine(settings: Settings) -> Engine:
    """Create a configured SQLAlchemy engine for SQLite or PostgreSQL."""
    database_url = settings.build_database_url()
    is_sqlite = str(database_url).startswith("sqlite")

    if is_sqlite:
        return create_engine(
            database_url,
            connect_args={"check_same_thread": False},
            pool_pre_ping=True,
        )

    return create_engine(
        database_url,
        pool_pre_ping=True,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        connect_args={"connect_timeout": 5},
    )


def init_db(settings: Settings | None = None) -> Engine:
    """Initialize the shared engine and session factory."""
    global _engine, _session_factory
    resolved_settings = settings or get_settings()
    if _engine is not None:
        _engine.dispose()

    _engine = create_db_engine(resolved_settings)
    _session_factory = sessionmaker(
        bind=_engine,
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
    )
    return _engine


def get_engine() -> Engine:
    """Return the active SQLAlchemy engine, initializing it lazily if needed."""
    if _engine is None:
        return init_db()
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    """Return the active sessionmaker, initializing it lazily if needed."""
    if _session_factory is None:
        init_db()
    assert _session_factory is not None  # noqa: S101
    return _session_factory


def create_tables() -> None:
    """Create database tables from registered ORM metadata."""
    # Ensure ORM models are imported before creating metadata
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=get_engine())


def dispose_db() -> None:
    """Dispose database connections cleanly during application shutdown."""
    global _engine, _session_factory
    if _engine is not None:
        _engine.dispose()
        logger.info("Database connection pool disposed")
    _engine = None
    _session_factory = None


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy session."""
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()


def check_database_health() -> tuple[bool, float, str | None]:
    """Execute a lightweight connectivity probe against the configured database."""
    started = time.perf_counter()
    try:
        with get_engine().connect() as connection:
            connection.execute(text("SELECT 1"))
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        return True, latency_ms, None
    except Exception as exc:
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        logger.warning("Database readiness check failed", extra={"error_type": type(exc).__name__})
        return False, latency_ms, f"{type(exc).__name__}: database unavailable"
