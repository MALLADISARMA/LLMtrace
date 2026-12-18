from fastapi.testclient import TestClient
from pydantic import SecretStr
import httpx

from examples.gemini_playground.app import app
import examples.gemini_playground.app as playground
from backend.gemini_pipeline import APPLICATION_NAME


client = TestClient(app)


def test_playground_page_loads():
    response = client.get("/")
    assert response.status_code == 200
    assert "Gemini test playground" in response.text


def test_playground_rejects_empty_prompt():
    response = client.post("/run", json={"prompt": ""})
    assert response.status_code == 422


class FakeResponse:
    def __init__(self, payload, status_code=200, request=None):
        self.payload = payload
        self.status_code = status_code
        self.request = request or httpx.Request("POST", "https://example.test")

    def json(self):
        return self.payload

    def raise_for_status(self):
        if self.status_code >= 400:
            response = httpx.Response(self.status_code, request=self.request)
            raise httpx.HTTPStatusError("provider error", request=self.request, response=response)


class FakeTelemetryClient:
    def __init__(self, trace_id="trace-internal"):
        self.trace_id = trace_id
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def get(self, path, **_kwargs):
        assert path == "/applications"
        return FakeResponse({"items": [{"id": "application-id", "name": APPLICATION_NAME}]})

    def post(self, path, json=None, **_kwargs):
        self.calls.append((path, json or {}))
        if path == "/traces":
            return FakeResponse({"id": self.trace_id})
        return FakeResponse({"id": f"span-{len(self.calls)}"})


def install_playground_mocks(monkeypatch, *, response_payload=None, gemini_status=200, health_error=False):
    telemetry = FakeTelemetryClient()
    monkeypatch.setattr(playground.settings, "gemini_api_key", SecretStr("test-key"))
    monkeypatch.setattr(playground.settings, "gemini_model", "gemini-test-model")
    monkeypatch.setattr(playground.httpx, "get", lambda *_args, **_kwargs: (_ for _ in ()).throw(httpx.ConnectError("offline")) if health_error else FakeResponse({"status": "ok"}))

    class FakeGeminiClient:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def post(self, _url, **_kwargs):
            return FakeResponse(response_payload or {
                "candidates": [{"content": {"parts": [{"text": "generated answer"}]}}],
                "usageMetadata": {"promptTokenCount": 11, "candidatesTokenCount": 7},
            }, status_code=gemini_status)

    def client_factory(*args, **kwargs):
        return telemetry if kwargs.get("base_url") == playground.API_BASE else FakeGeminiClient()

    monkeypatch.setattr(playground.httpx, "Client", client_factory)
    return telemetry


def test_playground_records_successful_trace_without_raw_prompt(monkeypatch):
    telemetry = install_playground_mocks(monkeypatch)
    prompt = "private prompt content"
    response = client.post("/run", json={"prompt": prompt})
    assert response.status_code == 200
    assert response.json()["prompt_tokens"] == 11
    assert response.json()["completion_tokens"] == 7
    assert response.json()["total_tokens"] == 18
    trace = next(payload for path, payload in telemetry.calls if path == "/traces")
    assert trace["prompt_tokens"] == 11 and trace["completion_tokens"] == 7 and trace["total_tokens"] == 18
    assert prompt not in str(telemetry.calls)
    root_span = next(payload for path, payload in telemetry.calls if path.endswith("/spans") and payload["span_type"] == "pipeline")
    assert root_span["input_data"] == {"prompt_characters": len(prompt)}


def test_playground_records_provider_failure(monkeypatch):
    telemetry = install_playground_mocks(monkeypatch, gemini_status=429)
    response = client.post("/run", json={"prompt": "test"})
    assert response.status_code == 502
    assert "Trace trace-internal was recorded" in response.json()["detail"]
    trace = next(payload for path, payload in telemetry.calls if path == "/traces")
    assert trace["status"] == "error"


def test_playground_handles_missing_key_and_unavailable_api(monkeypatch):
    monkeypatch.setattr(playground.settings, "gemini_api_key", None)
    assert client.post("/run", json={"prompt": "test"}).status_code == 503
    install_playground_mocks(monkeypatch, health_error=True)
    response = client.post("/run", json={"prompt": "test"})
    assert response.status_code == 503
    assert response.json()["detail"] == "LLMTrace API is unavailable."
