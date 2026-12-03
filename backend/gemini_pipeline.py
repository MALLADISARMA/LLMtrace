"""Run a real Gemini request and record its trace and spans in LLMTrace."""

from datetime import datetime, timezone
from urllib.parse import quote
from uuid import uuid4

import httpx

from backend.config import get_settings

API_BASE = "http://127.0.0.1:8000/api/v1"
APPLICATION_NAME = "Gemini local pipeline"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def duration_ms(start: datetime, end: datetime) -> int:
    return max(0, round((end - start).total_seconds() * 1000))


def get_or_create_application(api: httpx.Client) -> str:
    response = api.get("/applications", params={"environment": "Development", "page_size": 200})
    response.raise_for_status()
    existing = next(
        (
            item
            for item in response.json()["items"]
            if item["name"] == APPLICATION_NAME
        ),
        None,
    )
    if existing:
        return existing["id"]

    response = api.post(
        "/applications",
        json={
            "name": APPLICATION_NAME,
            "environment": "Development",
            "framework": "Gemini API",
            "description": "Local end-to-end Gemini telemetry test",
        },
    )
    response.raise_for_status()
    return response.json()["id"]


def record_run(
    api: httpx.Client,
    application_id: str,
    started: datetime,
    finished: datetime,
    status: str,
    prompt_tokens: int,
    completion_tokens: int,
    prompt_characters: int,
    response_characters: int,
) -> str:
    response = api.post(
        "/traces",
        json={
            "application_id": application_id,
            "trace_id": str(uuid4()),
            "name": "Gemini generation pipeline",
            "status": status,
            "start_time": started.isoformat(),
            "end_time": finished.isoformat(),
            "duration": duration_ms(started, finished),
            "model_name": get_settings().gemini_model,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
            "metadata": {"source": "local-gemini-pipeline"},
        },
    )
    response.raise_for_status()
    trace = response.json()
    trace_id = trace["id"]

    root = api.post(
        f"/traces/{trace_id}/spans",
        json={
            "name": "Gemini pipeline",
            "span_type": "pipeline",
            "status": status,
            "start_time": started.isoformat(),
            "end_time": finished.isoformat(),
            "duration": duration_ms(started, finished),
            "input_data": {"prompt_characters": prompt_characters},
            "output_data": {"response_characters": response_characters},
            "metadata": {"source": "local-gemini-pipeline"},
        },
    )
    root.raise_for_status()

    stage_started = started
    stage_finished = finished
    stage = api.post(
        f"/traces/{trace_id}/spans",
        json={
            "parent_span_id": root.json()["id"],
            "name": "Gemini generateContent",
            "span_type": "llm",
            "status": status,
            "start_time": stage_started.isoformat(),
            "end_time": stage_finished.isoformat(),
            "duration": duration_ms(stage_started, stage_finished),
            "metadata": {"provider": "google-gemini"},
        },
    )
    stage.raise_for_status()
    return trace_id


def main() -> None:
    settings = get_settings()
    if settings.gemini_api_key is None or not settings.gemini_api_key.get_secret_value():
        raise SystemExit(
            "GEMINI_API_KEY is missing. Add GEMINI_API_KEY=your-key to .env, then rerun."
        )
    prompt = input("Enter a prompt to send to Gemini: ").strip()
    if not prompt:
        raise SystemExit("Prompt cannot be empty.")

    with httpx.Client(base_url=API_BASE, timeout=20) as api:
        application_id = get_or_create_application(api)

    started = utc_now()
    finished = started
    response_text = ""
    prompt_tokens = 0
    completion_tokens = 0
    run_status = "success"
    failure: str | None = None

    endpoint = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{quote(settings.gemini_model, safe='')}:generateContent"
    )
    try:
        with httpx.Client(
            timeout=60,
            headers={"x-goog-api-key": settings.gemini_api_key.get_secret_value()},
        ) as gemini:
            response = gemini.post(
                endpoint,
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"maxOutputTokens": 128},
                },
            )
            response.raise_for_status()
        result = response.json()
        candidates = result.get("candidates", [])
        if candidates:
            response_text = "".join(
                part.get("text", "")
                for part in candidates[0].get("content", {}).get("parts", [])
            )
        if not response_text:
            run_status = "error"
            failure = "Gemini returned no text candidate."
        usage = result.get("usageMetadata", {})
        prompt_tokens = int(usage.get("promptTokenCount", 0))
        completion_tokens = int(usage.get("candidatesTokenCount", 0))
    except httpx.HTTPStatusError as exc:
        run_status = "error"
        failure = f"Gemini returned HTTP {exc.response.status_code}."
    except httpx.RequestError as exc:
        run_status = "error"
        failure = f"Gemini request failed: {type(exc).__name__}."
    finally:
        finished = utc_now()

    with httpx.Client(base_url=API_BASE, timeout=20) as api:
        trace_id = record_run(
            api,
            application_id,
            started,
            finished,
            run_status,
            prompt_tokens,
            completion_tokens,
            len(prompt),
            len(response_text),
        )

    print(f"Trace recorded: {trace_id} ({run_status})")
    if failure:
        raise SystemExit(failure)
    print(f"Gemini response: {response_text}")
    print(f"Token usage: {prompt_tokens} prompt, {completion_tokens} completion")
    print(f"View trace: http://127.0.0.1:8000/api/v1/traces/{trace_id}/spans")


if __name__ == "__main__":
    main()
