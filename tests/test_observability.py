from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.main import app


client = TestClient(app)


def create_application(name: str | None = None) -> str:
    response = client.post("/api/v1/applications", json={
        "name": name or f"observability-{uuid4()}", "environment": "Development", "framework": "pytest",
    })
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["request_count"] == 0 and body["error_rate"] == 0
    return body["id"]


def create_trace(application_id: str, *, status: str = "success", start: datetime | None = None,
                 duration: int = 100, prompt_tokens: int = 2, completion_tokens: int = 3,
                 estimated_cost: float = 0.25) -> dict:
    started = start or datetime.now(timezone.utc)
    response = client.post("/api/v1/traces", json={
        "application_id": application_id, "trace_id": str(uuid4()), "name": "test generation",
        "status": status, "start_time": started.isoformat(),
        "end_time": (started + timedelta(milliseconds=duration)).isoformat(), "duration": duration,
        "prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens,
        "estimated_cost": estimated_cost,
    })
    assert response.status_code == 201, response.text
    return response.json()


def test_duplicate_application_returns_conflict_and_trimmed_name():
    name = f"duplicate-{uuid4()}"
    first = client.post("/api/v1/applications", json={"name": f" {name} ", "environment": "Development"})
    assert first.status_code == 201
    assert first.json()["name"] == name
    duplicate = client.post("/api/v1/applications", json={"name": name, "environment": "Development"})
    assert duplicate.status_code == 409
    client.delete(f"/api/v1/applications/{first.json()['id']}")


def test_trace_filters_pagination_sort_and_application_name():
    application_id = create_application()
    try:
        now = datetime.now(timezone.utc)
        first = create_trace(application_id, start=now - timedelta(minutes=2), duration=200)
        second = create_trace(application_id, start=now - timedelta(minutes=1), status="error", duration=500)
        page = client.get("/api/v1/traces", params={"application_id": application_id, "status": "error", "q": "test generation", "page": 1, "page_size": 1, "sort": "duration"})
        assert page.status_code == 200
        assert page.json()["total"] == 1
        assert page.json()["items"][0]["id"] == second["id"]
        assert page.json()["items"][0]["application_name"]
        invalid = client.get("/api/v1/traces", params={"sort": "invalid"})
        assert invalid.status_code == 422
        other_page = client.get("/api/v1/traces", params={"application_id": application_id, "page": 2, "page_size": 1})
        assert other_page.json()["total"] == 2
        assert len(other_page.json()["items"]) == 1
        assert client.get(f"/api/v1/traces/{first['id']}").json()["id"] == first["id"]
    finally:
        client.delete(f"/api/v1/applications/{application_id}")


def test_invalid_trace_relationship_and_token_or_time_invariants():
    invalid_app = client.post("/api/v1/traces", json={
        "application_id": str(uuid4()), "trace_id": str(uuid4()), "name": "bad", "start_time": datetime.now(timezone.utc).isoformat(),
    })
    assert invalid_app.status_code == 404
    application_id = create_application()
    try:
        base = {"application_id": application_id, "trace_id": str(uuid4()), "name": "invalid", "start_time": datetime.now(timezone.utc).isoformat()}
        assert client.post("/api/v1/traces", json={**base, "prompt_tokens": 2, "completion_tokens": 3, "total_tokens": 9}).status_code == 422
        assert client.post("/api/v1/traces", json={**base, "end_time": (datetime.now(timezone.utc)-timedelta(days=1)).isoformat()}).status_code == 422
        created = client.post("/api/v1/traces", json={**base, "prompt_tokens": 2, "completion_tokens": 3})
        assert created.status_code == 201
        assert created.json()["total_tokens"] == 5
        duplicate = client.post("/api/v1/traces", json={**base})
        assert duplicate.status_code == 409
    finally:
        client.delete(f"/api/v1/applications/{application_id}")


def test_span_parent_validation_and_ordering():
    app_id = create_application()
    other_app_id = create_application()
    try:
        trace = create_trace(app_id)
        other_trace = create_trace(other_app_id)
        start = datetime.now(timezone.utc)
        root = client.post(f"/api/v1/traces/{trace['id']}/spans", json={
            "name": "root", "span_type": "pipeline", "status": "success", "start_time": start.isoformat(),
            "end_time": (start + timedelta(milliseconds=50)).isoformat(), "duration": 50,
        })
        child = client.post(f"/api/v1/traces/{trace['id']}/spans", json={
            "name": "child", "span_type": "llm", "parent_span_id": root.json()["id"], "status": "success",
            "start_time": (start + timedelta(milliseconds=1)).isoformat(), "duration": 10,
        })
        assert root.status_code == child.status_code == 201
        other_root = client.post(f"/api/v1/traces/{other_trace['id']}/spans", json={
            "name": "other root", "span_type": "pipeline", "start_time": start.isoformat(),
        })
        assert other_root.status_code == 201
        cross_trace = client.post(f"/api/v1/traces/{trace['id']}/spans", json={
            "name": "bad child", "span_type": "llm", "parent_span_id": other_root.json()["id"],
            "start_time": start.isoformat(),
        })
        assert cross_trace.status_code == 400
        spans = client.get(f"/api/v1/traces/{trace['id']}/spans").json()
        assert [span["name"] for span in spans] == ["root", "child"]
        assert spans[1]["parent_span_id"] == spans[0]["id"]
        invalid_time = client.post(f"/api/v1/traces/{trace['id']}/spans", json={
            "name": "invalid", "span_type": "llm", "start_time": start.isoformat(),
            "end_time": (start-timedelta(seconds=1)).isoformat(),
        })
        assert invalid_time.status_code == 422
    finally:
        client.delete(f"/api/v1/applications/{app_id}")
        client.delete(f"/api/v1/applications/{other_app_id}")


def test_log_and_event_relationship_filters_and_metadata():
    app_id = create_application()
    other_id = create_application()
    try:
        trace = create_trace(app_id)
        foreign_trace = create_trace(other_id)
        now = datetime.now(timezone.utc).isoformat()
        bad_log = client.post("/api/v1/logs", json={"application_id": app_id, "trace_id": foreign_trace["id"], "message": "bad"})
        assert bad_log.status_code == 400
        bad_event = client.post("/api/v1/events", json={"application_id": app_id, "trace_id": foreign_trace["id"], "event_type": "bad", "message": "bad"})
        assert bad_event.status_code == 400
        log = client.post("/api/v1/logs", json={"application_id": app_id, "trace_id": trace["id"], "log_level": "ERROR", "message": "needle failure", "timestamp": now, "metadata": {"attempt": 2}})
        event = client.post("/api/v1/events", json={"application_id": app_id, "trace_id": trace["id"], "event_type": "provider.error", "message": "provider unavailable", "severity": "error", "timestamp": now, "metadata": {"code": 503}})
        assert log.status_code == event.status_code == 201
        logs = client.get("/api/v1/logs", params={"application_id": app_id, "level": "ERROR", "q": "needle", "page_size": 1}).json()
        events = client.get("/api/v1/events", params={"application_id": app_id, "severity": "error", "trace_id": trace["id"], "q": "provider", "page_size": 1}).json()
        assert logs["total"] == events["total"] == 1
        assert logs["items"][0]["metadata"] == {"attempt": 2}
        assert events["items"][0]["metadata"] == {"code": 503}
        assert events["items"][0]["application_name"]
    finally:
        client.delete(f"/api/v1/applications/{app_id}")
        client.delete(f"/api/v1/applications/{other_id}")


def test_metrics_time_range_and_application_aggregation():
    app_id = create_application()
    other_id = create_application()
    try:
        now = datetime.now(timezone.utc).replace(microsecond=0)
        create_trace(app_id, start=now - timedelta(hours=2), duration=100, prompt_tokens=4, completion_tokens=6, estimated_cost=0.1)
        create_trace(app_id, start=now - timedelta(hours=1), duration=300, prompt_tokens=10, completion_tokens=10, status="error", estimated_cost=0.3)
        create_trace(other_id, start=now - timedelta(hours=1), duration=900, prompt_tokens=100, completion_tokens=100, estimated_cost=2)
        params = {"application_id": app_id, "from": (now-timedelta(days=1)).isoformat(), "to": (now+timedelta(minutes=1)).isoformat()}
        summary = client.get("/api/v1/metrics/summary", params=params)
        assert summary.status_code == 200
        body = summary.json()
        assert body["total_traces"] == 2
        assert body["average_latency_ms"] == 200
        assert body["total_errors"] == 1
        assert body["error_rate"] == 50
        assert body["total_tokens"] == 30
        assert body["estimated_cost"] == 0.4
        assert body["estimated_cost_is_submitted"] is True
        assert len(body["request_trends"]) == 2
        assert client.get("/api/v1/metrics/summary", params={"from": now.isoformat(), "to": (now-timedelta(days=1)).isoformat()}).status_code == 422
    finally:
        client.delete(f"/api/v1/applications/{app_id}")
        client.delete(f"/api/v1/applications/{other_id}")


def test_test_run_validation_and_detail_endpoint():
    app_id = create_application()
    try:
        started = datetime.now(timezone.utc)
        invalid = client.post("/api/v1/test-runs", json={"application_id": app_id, "name": "bad", "total_tests": 1, "passed_tests": 1, "failed_tests": 1, "start_time": started.isoformat()})
        assert invalid.status_code == 422
        created = client.post("/api/v1/test-runs", json={"application_id": app_id, "name": "stored suite", "total_tests": 2, "passed_tests": 1, "failed_tests": 1, "start_time": started.isoformat(), "summary": {"origin": "test"}})
        assert created.status_code == 201
        run_id = created.json()["id"]
        detail = client.get(f"/api/v1/test-runs/{run_id}")
        assert detail.status_code == 200
        assert detail.json()["application_name"]
        assert detail.json()["summary"] == {"origin": "test"}
    finally:
        client.delete(f"/api/v1/applications/{app_id}")


def test_incident_trace_validation_resolution_and_reopening():
    app_id = create_application()
    other_id = create_application()
    try:
        trace = create_trace(app_id)
        foreign_trace = create_trace(other_id)
        created = client.post("/api/v1/incidents", json={"application_id": app_id, "trace_id": foreign_trace["id"], "title": "invalid trace"})
        assert created.status_code == 400
        response = client.post("/api/v1/incidents", json={"application_id": app_id, "trace_id": trace["id"], "title": "test incident"})
        assert response.status_code == 201
        incident_id = response.json()["id"]
        resolved = client.patch(f"/api/v1/incidents/{incident_id}", json={"status": "resolved"})
        assert resolved.status_code == 200 and resolved.json()["resolved_at"]
        reopened = client.patch(f"/api/v1/incidents/{incident_id}", json={"status": "investigating"})
        assert reopened.status_code == 200 and reopened.json()["resolved_at"] is None
        assert reopened.json()["trace_id"] == trace["id"]
    finally:
        client.delete(f"/api/v1/applications/{app_id}")
        client.delete(f"/api/v1/applications/{other_id}")


def test_diagnosis_storage_and_incident_retrieval():
    app_id = create_application()
    try:
        incident = client.post("/api/v1/incidents", json={"application_id": app_id, "title": "diagnosis target"}).json()
        diagnosis = client.post("/api/v1/diagnoses", json={"incident_id": incident["id"], "diagnosis_type": "manual", "summary": "Stored only", "recommendations": ["Inspect trace"], "evidence": [{"source": "operator"}]})
        assert diagnosis.status_code == 201
        diagnosis_id = diagnosis.json()["id"]
        assert client.get(f"/api/v1/diagnoses/{diagnosis_id}").json()["summary"] == "Stored only"
        assert client.get(f"/api/v1/incidents/{incident['id']}/diagnoses").json()[0]["evidence"] == [{"source": "operator"}]
    finally:
        client.delete(f"/api/v1/applications/{app_id}")
