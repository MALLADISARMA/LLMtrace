from datetime import datetime, timezone
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.main import app


client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["database"] in {"connected", "disconnected"}


def test_application_validation():
    response = client.post("/api/v1/applications", json={"name": "", "environment": "Production"})
    assert response.status_code == 422


def test_application_crud():
    payload = {"name": f"Pytest application {uuid4()}", "environment": "Development", "framework": "pytest", "metadata": {"test": True}}
    response = client.post("/api/v1/applications", json=payload)
    assert response.status_code == 201
    app_id = response.json()["id"]
    assert client.get(f"/api/v1/applications/{app_id}").status_code == 200
    update = client.patch(f"/api/v1/applications/{app_id}", json={"status": "inactive"})
    assert update.status_code == 200
    assert update.json()["status"] == "inactive"
    assert client.delete(f"/api/v1/applications/{app_id}").status_code == 204


def test_application_request_and_latency_aggregates():
    app_response = client.post(
        "/api/v1/applications",
        json={"name": f"Aggregate test {uuid4()}", "environment": "Development"},
    )
    assert app_response.status_code == 201
    app_id = app_response.json()["id"]

    try:
        start_time = datetime.now(timezone.utc).isoformat()
        for trace_status, duration in (("success", 100), ("error", 300)):
            trace_response = client.post(
                "/api/v1/traces",
                json={
                    "application_id": app_id,
                    "trace_id": str(uuid4()),
                    "name": "Aggregate test trace",
                    "status": trace_status,
                    "start_time": start_time,
                    "duration": duration,
                },
            )
            assert trace_response.status_code == 201

        page = client.get("/api/v1/applications", params={"page_size": 200})
        app_summary = next(item for item in page.json()["items"] if item["id"] == app_id)
        assert app_summary["request_count"] == 2
        assert app_summary["average_latency_ms"] == 200
        assert app_summary["error_rate"] == 50

        detail = client.get(f"/api/v1/applications/{app_id}")
        assert detail.json()["request_count"] == 2
        assert detail.json()["average_latency_ms"] == 200
    finally:
        client.delete(f"/api/v1/applications/{app_id}")
