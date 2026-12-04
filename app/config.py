"""Environment-based application configuration for CloudDeploy."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    """Typed runtime settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = Field(default="CloudDeploy")
    app_env: str = Field(default="development")
    app_version: str = Field(default="1.0.0")
    log_level: str = Field(default="INFO")
    port: int = Field(default=8000, ge=1, le=65535)

    git_sha: str = Field(default="local")
    aws_region: str = Field(default="us-east-1")

    # Database settings: supports direct DATABASE_URL, discrete DB_* vars
    # (injected via AWS Secrets Manager in ECS), or local SQLite fallback.
    database_url: str | None = Field(default=None)
    db_host: str | None = Field(default=None)
    db_port: int = Field(default=5432, ge=1, le=65535)
    db_name: str = Field(default="clouddeploy")
    db_username: str | None = Field(default=None)
    db_password: str | None = Field(default=None)
    db_sslmode: str = Field(default="prefer")
    allow_sqlite_fallback: bool = Field(default=True)
    sqlite_path: str = Field(default="./data/clouddeploy.db")
    db_pool_size: int = Field(default=5, ge=1, le=100)
    db_max_overflow: int = Field(default=10, ge=0, le=100)

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, value: str) -> str:
        allowed = {"CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"}
        normalized = value.strip().upper()
        if normalized not in allowed:
            raise ValueError(f"LOG_LEVEL must be one of {sorted(allowed)}, got '{value}'")
        return normalized

    @field_validator("app_env")
    @classmethod
    def validate_app_env(cls, value: str) -> str:
        return value.strip().lower()

    def build_database_url(self) -> str | URL:
        """Resolve the SQLAlchemy database URL safely without leaking secrets."""
        if self.database_url and self.database_url.strip():
            return self.database_url.strip()

        if self.db_host and self.db_username and self.db_password:
            return URL.create(
                drivername="postgresql+psycopg2",
                username=self.db_username,
                password=self.db_password,
                host=self.db_host,
                port=self.db_port,
                database=self.db_name,
                query={"sslmode": self.db_sslmode},
            )

        if self.allow_sqlite_fallback:
            if self.sqlite_path != ":memory:":
                Path(self.sqlite_path).parent.mkdir(parents=True, exist_ok=True)
            return f"sqlite:///{self.sqlite_path}"

        raise ValueError(
            "Database configuration incomplete: provide DATABASE_URL or "
            "DB_HOST/DB_USERNAME/DB_PASSWORD, or set ALLOW_SQLITE_FALLBACK=true."
        )

    @property
    def database_backend(self) -> str:
        """Return a human-readable database backend name without credentials."""
        resolved = self.build_database_url()
        raw = str(resolved)
        if raw.startswith("sqlite"):
            return "sqlite"
        if raw.startswith("postgresql"):
            return "postgresql"
        return "other"


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
