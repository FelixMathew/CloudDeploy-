"""Integration tests for the /api/v1/deployments CRUD API."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_create_and_fetch_deployment(client: TestClient) -> None:
    create_payload = {
        "service_name": "clouddeploy-api",
        "environment": "production",
        "version": "v1.4.2",
        "image_tag": "sha-1a2b3c4",
        "status": "in_progress",
        "commit_sha": "1a2b3c4d5e6f",
        "deployed_by": "github-actions",
        "notes": "Rolling deployment via ECS circuit breaker",
    }
    create_resp = client.post("/api/v1/deployments", json=create_payload)
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["id"] >= 1
    assert created["service_name"] == "clouddeploy-api"
    assert created["environment"] == "production"
    assert created["status"] == "in_progress"

    get_resp = client.get(f"/api/v1/deployments/{created['id']}")
    assert get_resp.status_code == 200
    assert get_resp.json()["image_tag"] == "sha-1a2b3c4"


def test_list_deployments_with_filters_and_pagination(client: TestClient) -> None:
    samples = [
        {
            "service_name": "orders-api",
            "environment": "dev",
            "version": "v1.0.0",
            "image_tag": "sha-1111111",
            "status": "succeeded",
        },
        {
            "service_name": "payments-api",
            "environment": "production",
            "version": "v2.1.0",
            "image_tag": "sha-2222222",
            "status": "succeeded",
        },
        {
            "service_name": "billing-worker",
            "environment": "production",
            "version": "v2.1.1",
            "image_tag": "sha-3333333",
            "status": "failed",
        },
    ]
    for item in samples:
        res = client.post("/api/v1/deployments", json=item)
        assert res.status_code == 201

    prod_resp = client.get("/api/v1/deployments", params={"environment": "production"})
    assert prod_resp.status_code == 200
    assert prod_resp.json()["total"] == 2

    status_resp = client.get(
        "/api/v1/deployments",
        params={"environment": "production", "status": "succeeded"},
    )
    assert status_resp.status_code == 200
    assert status_resp.json()["total"] == 1
    assert status_resp.json()["items"][0]["service_name"] == "payments-api"

    paged_resp = client.get("/api/v1/deployments", params={"limit": 1, "offset": 1})
    assert paged_resp.status_code == 200
    paged = paged_resp.json()
    assert paged["total"] == 3
    assert len(paged["items"]) == 1


def test_update_and_delete_deployment(client: TestClient) -> None:
    create_resp = client.post(
        "/api/v1/deployments",
        json={
            "service_name": "clouddeploy-api",
            "environment": "staging",
            "version": "v1.5.0",
            "image_tag": "sha-abcdef1",
            "status": "pending",
        },
    )
    assert create_resp.status_code == 201
    deployment_id = create_resp.json()["id"]

    patch_resp = client.patch(
        f"/api/v1/deployments/{deployment_id}",
        json={"status": "succeeded", "notes": "ECS service stabilized"},
    )
    assert patch_resp.status_code == 200
    patched = patch_resp.json()
    assert patched["status"] == "succeeded"
    assert patched["notes"] == "ECS service stabilized"

    delete_resp = client.delete(f"/api/v1/deployments/{deployment_id}")
    assert delete_resp.status_code == 204

    not_found_resp = client.get(f"/api/v1/deployments/{deployment_id}")
    assert not_found_resp.status_code == 404
    assert not_found_resp.json()["error"] == "http_error"


def test_validation_error_returns_standardized_422(client: TestClient) -> None:
    response = client.post(
        "/api/v1/deployments",
        json={
            "service_name": "   ",
            "environment": "invalid-env",
            "version": "v1.0.0",
            "image_tag": "sha-1234567",
        },
    )
    assert response.status_code == 422
    payload = response.json()
    assert payload["error"] == "validation_error"
    assert "request_id" in payload


def test_missing_deployment_returns_404_for_patch_and_delete(client: TestClient) -> None:
    patch_resp = client.patch("/api/v1/deployments/99999", json={"status": "failed"})
    assert patch_resp.status_code == 404

    delete_resp = client.delete("/api/v1/deployments/99999")
    assert delete_resp.status_code == 404
