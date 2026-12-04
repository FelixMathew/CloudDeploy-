from __future__ import annotations

import json
import logging

import pytest
from app.config import Settings
from app.logging_config import JsonFormatter, request_id_ctx
from pydantic import ValidationError


def test_discrete_postgres_credentials_build_encoded_url() -> None:
    settings = Settings(
        db_host="rds-internal.example.internal",
        db_port=5432,
        db_name="clouddeploy",
        db_username="app_user",
        db_password="p@ss:word/with?special#chars",
        db_sslmode="require",
        allow_sqlite_fallback=False,
    )
    url = settings.build_database_url()
    rendered = url.render_as_string(hide_password=False)  # type: ignore[union-attr]
    assert rendered.startswith("postgresql+psycopg2://app_user:")
    assert "@rds-internal.example.internal:5432/clouddeploy" in rendered
    assert "sslmode=require" in rendered
    assert settings.database_backend == "postgresql"


def test_explicit_database_url_takes_precedence() -> None:
    settings = Settings(
        database_url="sqlite:///./custom_explicit.db",
        db_host="ignored-host",
        db_username="ignored",
        db_password="ignored",
    )
    assert settings.build_database_url() == "sqlite:///./custom_explicit.db"
    assert settings.database_backend == "sqlite"


def test_missing_database_config_raises_when_fallback_disabled() -> None:
    settings = Settings(
        database_url=None,
        db_host=None,
        allow_sqlite_fallback=False,
    )
    with pytest.raises(ValueError, match="Database configuration incomplete"):
        settings.build_database_url()


def test_invalid_log_level_rejected() -> None:
    with pytest.raises(ValidationError, match="LOG_LEVEL"):
        Settings(log_level="VERBOSE")


def test_json_formatter_emits_structured_cloudwatch_payload() -> None:
    formatter = JsonFormatter(
        service_name="CloudDeploy",
        environment="production",
        git_sha="abc1234",
    )
    token = request_id_ctx.set("req-xyz-789")
    try:
        record = logging.LogRecord(
            name="app.test",
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg="Deployment event logged",
            args=(),
            exc_info=None,
        )
        record.deployment_id = 42
        record.color_message = "\x1b[1mDeployment event logged\x1b[0m"
        formatted = formatter.format(record)
    finally:
        request_id_ctx.reset(token)

    parsed = json.loads(formatted)
    assert parsed["level"] == "INFO"
    assert parsed["service"] == "CloudDeploy"
    assert parsed["environment"] == "production"
    assert parsed["git_sha"] == "abc1234"
    assert parsed["request_id"] == "req-xyz-789"
    assert parsed["deployment_id"] == 42
    assert "color_message" not in parsed
    assert parsed["message"] == "Deployment event logged"
