"""Pydantic request and response schemas for CloudDeploy."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DeploymentEnvironment(StrEnum):
    """Supported deployment target environments."""

    DEV = "dev"
    STAGING = "staging"
    PRODUCTION = "production"


class DeploymentStatus(StrEnum):
    """Lifecycle states for a deployment record."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


class AppInfoResponse(BaseModel):
    """Root endpoint response summarizing service metadata."""

    service: str
    version: str
    environment: str
    git_sha: str
    status: str
    docs_url: str
    health_url: str
    ready_url: str
    timestamp: datetime


class HealthResponse(BaseModel):
    """Liveness check response."""

    status: str
    service: str
    version: str
    environment: str
    uptime_seconds: float
    timestamp: datetime


class DatabaseStatus(BaseModel):
    """Database probe details returned by /ready."""

    connected: bool
    backend: str
    latency_ms: float
    error: str | None = None


class ReadyResponse(BaseModel):
    """Readiness check response including backing service connectivity."""

    status: str
    database: DatabaseStatus
    timestamp: datetime


class DeploymentCreate(BaseModel):
    """Payload to create a new deployment audit record."""

    service_name: str = Field(..., min_length=2, max_length=100, examples=["clouddeploy-api"])
    environment: DeploymentEnvironment = Field(default=DeploymentEnvironment.DEV)
    version: str = Field(..., min_length=1, max_length=64, examples=["v1.2.0"])
    image_tag: str = Field(..., min_length=1, max_length=128, examples=["sha-9f8e7d6"])
    status: DeploymentStatus = Field(default=DeploymentStatus.PENDING)
    commit_sha: str | None = Field(default=None, min_length=7, max_length=64, examples=["9f8e7d6a"])
    deployed_by: str = Field(default="github-actions", min_length=2, max_length=100)
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("service_name", "version", "image_tag", "deployed_by")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank or whitespace only")
        return cleaned


class DeploymentStatusUpdate(BaseModel):
    """Payload to update deployment lifecycle status and notes."""

    status: DeploymentStatus
    notes: str | None = Field(default=None, max_length=1000)


class DeploymentResponse(BaseModel):
    """Serialized deployment record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    service_name: str
    environment: DeploymentEnvironment
    version: str
    image_tag: str
    status: DeploymentStatus
    commit_sha: str | None
    deployed_by: str
    notes: str | None
    created_at: datetime
    updated_at: datetime


class DeploymentListResponse(BaseModel):
    """Paginated collection of deployment records."""

    total: int
    limit: int
    offset: int
    items: list[DeploymentResponse]


class ErrorResponse(BaseModel):
    """Standardized error payload returned on HTTP failures."""

    error: str
    detail: str | list[dict[str, object]]
    request_id: str
