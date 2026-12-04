"""Shared pytest fixtures for CloudDeploy unit and integration tests."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest
from app.config import Settings
from app.main import create_app
from fastapi.testclient import TestClient


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
    """Create isolated test settings backed by a temporary SQLite database."""
    db_file = tmp_path / "clouddeploy_test.db"
    return Settings(
        app_name="CloudDeploy",
        app_env="test",
        app_version="1.0.0",
        log_level="WARNING",
        git_sha="testsha",
        database_url=f"sqlite:///{db_file.as_posix()}",
        allow_sqlite_fallback=False,
    )


@pytest.fixture
def client(test_settings: Settings) -> Generator[TestClient, None, None]:
    """Yield a FastAPI TestClient with lifespan management enabled."""
    application = create_app(settings_override=test_settings)
    with TestClient(application) as test_client:
        yield test_client
