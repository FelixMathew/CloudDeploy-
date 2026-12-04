from __future__ import annotations

import logging
import time
from collections.abc import Generator

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    pass


_engine: Engine | None = None


def create_db_engine(settings: Settings) -> Engine:
    database_url = settings.build_database_url()
    if str(database_url).startswith("sqlite"):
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
    global _engine
    resolved = settings or get_settings()
    if _engine is not None:
        _engine.dispose()
    _engine = create_db_engine(resolved)
    return _engine


def get_engine() -> Engine:
    if _engine is None:
        return init_db()
    return _engine


def create_tables() -> None:
    import app.models  # noqa: F401  # Register ORM models before metadata creation

    Base.metadata.create_all(bind=get_engine())


def dispose_db() -> None:
    global _engine
    if _engine is not None:
        _engine.dispose()
        _engine = None
        logger.info("Database connection pool disposed")


def get_db() -> Generator[Session, None, None]:
    with Session(get_engine(), expire_on_commit=False) as session:
        yield session


def check_database_health() -> tuple[bool, float, str | None]:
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
