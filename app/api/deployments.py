"""Sample business API endpoints for managing deployment audit records."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import DeploymentRecord
from app.schemas import (
    DeploymentCreate,
    DeploymentEnvironment,
    DeploymentListResponse,
    DeploymentResponse,
    DeploymentStatus,
    DeploymentStatusUpdate,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/deployments", tags=["Deployments"])


@router.get("", response_model=DeploymentListResponse, summary="List deployments")
def list_deployments(
    environment: DeploymentEnvironment | None = Query(default=None),
    deployment_status: DeploymentStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> DeploymentListResponse:
    """Return paginated deployment records filtered optionally by environment or status."""
    filters = []
    if environment is not None:
        filters.append(DeploymentRecord.environment == environment.value)
    if deployment_status is not None:
        filters.append(DeploymentRecord.status == deployment_status.value)

    count_stmt = select(func.count()).select_from(DeploymentRecord)
    items_stmt = (
        select(DeploymentRecord)
        .order_by(DeploymentRecord.created_at.desc(), DeploymentRecord.id.desc())
        .offset(offset)
        .limit(limit)
    )
    if filters:
        count_stmt = count_stmt.where(*filters)
        items_stmt = items_stmt.where(*filters)

    total = db.scalar(count_stmt) or 0
    rows = db.scalars(items_stmt).all()

    return DeploymentListResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[DeploymentResponse.model_validate(row) for row in rows],
    )


@router.post(
    "",
    response_model=DeploymentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record a new deployment",
)
def create_deployment(
    payload: DeploymentCreate,
    db: Session = Depends(get_db),
) -> DeploymentResponse:
    """Persist a new deployment audit entry."""
    record = DeploymentRecord(
        service_name=payload.service_name,
        environment=payload.environment.value,
        version=payload.version,
        image_tag=payload.image_tag,
        status=payload.status.value,
        commit_sha=payload.commit_sha,
        deployed_by=payload.deployed_by,
        notes=payload.notes,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    logger.info(
        "Deployment recorded",
        extra={
            "deployment_id": record.id,
            "target_service": record.service_name,
            "target_env": record.environment,
            "deployment_status": record.status,
        },
    )
    return DeploymentResponse.model_validate(record)


@router.get("/{deployment_id}", response_model=DeploymentResponse, summary="Get deployment by ID")
def get_deployment(
    deployment_id: int,
    db: Session = Depends(get_db),
) -> DeploymentResponse:
    """Retrieve a single deployment record by its numeric ID."""
    record = db.get(DeploymentRecord, deployment_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Deployment {deployment_id} not found",
        )
    return DeploymentResponse.model_validate(record)


@router.patch(
    "/{deployment_id}",
    response_model=DeploymentResponse,
    summary="Update deployment status",
)
def update_deployment_status(
    deployment_id: int,
    payload: DeploymentStatusUpdate,
    db: Session = Depends(get_db),
) -> DeploymentResponse:
    """Update the status and optional operational notes of an existing deployment."""
    record = db.get(DeploymentRecord, deployment_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Deployment {deployment_id} not found",
        )

    record.status = payload.status.value
    if payload.notes is not None:
        record.notes = payload.notes

    db.commit()
    db.refresh(record)

    logger.info(
        "Deployment status updated",
        extra={
            "deployment_id": record.id,
            "deployment_status": record.status,
        },
    )
    return DeploymentResponse.model_validate(record)


@router.delete(
    "/{deployment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a deployment record",
)
def delete_deployment(
    deployment_id: int,
    db: Session = Depends(get_db),
) -> Response:
    """Delete a deployment record by ID."""
    record = db.get(DeploymentRecord, deployment_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Deployment {deployment_id} not found",
        )

    db.delete(record)
    db.commit()
    logger.info("Deployment deleted", extra={"deployment_id": deployment_id})
    return Response(status_code=status.HTTP_204_NO_CONTENT)
