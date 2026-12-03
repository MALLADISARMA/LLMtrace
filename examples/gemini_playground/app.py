from pathlib import Path
from urllib.parse import quote

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend.config import get_settings
from backend.gemini_pipeline import (
    API_BASE,
    get_or_create_application,
    record_run,
    utc_now,
)


INDEX_FILE = Path(__file__).with_name("index.html")
settings = get_settings()

app = FastAPI(title="LLMTrace Gemini Playground", docs_url=None, redoc_url=None)


class PromptRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=4000)


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(INDEX_FILE)


@app.post("/run")
def run_prompt(request: PromptRequest):
    if settings.gemini_api_key is None or not settings.gemini_api_key.get_secret_value():
        raise HTTPException(status_code=503, detail="GEMINI_API_KEY is not configured in the project .env file.")

    with httpx.Client(base_url=API_BASE, timeout=20) as telemetry_api:
        try:
            applications = httpx.get("http://127.0.0.1:8000/health", timeout=5)
            applications.raise_for_status()
            application_id = get_or_create_application(telemetry_api)
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=503, detail="LLMTrace API is unavailable.") from exc

    started = utc_now()
    finished = started
    status = "success"
    response_text = ""
    prompt_tokens = 0
    completion_tokens = 0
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
                    "contents": [{"parts": [{"text": request.prompt}]}],
                    "generationConfig": {"maxOutputTokens": 512},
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
            status = "error"
            failure = "Gemini returned no generated text."
        usage = result.get("usageMetadata", {})
        prompt_tokens = int(usage.get("promptTokenCount", 0))
        completion_tokens = int(usage.get("candidatesTokenCount", 0))
    except httpx.HTTPStatusError as exc:
        status = "error"
        failure = f"Gemini returned HTTP {exc.response.status_code}."
    except httpx.RequestError as exc:
        status = "error"
        failure = f"Gemini request failed: {type(exc).__name__}."
    finally:
        finished = utc_now()

    with httpx.Client(base_url=API_BASE, timeout=20) as telemetry_api:
        try:
            trace_id = record_run(
                telemetry_api,
                application_id,
                started,
                finished,
                status,
                prompt_tokens,
                completion_tokens,
                len(request.prompt),
                len(response_text),
            )
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=503, detail="Could not save this run to LLMTrace.") from exc

    if failure:
        raise HTTPException(status_code=502, detail=f"{failure} Trace {trace_id} was recorded.")

    return {
        "response": response_text,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": prompt_tokens + completion_tokens,
        "prompt_characters": len(request.prompt),
        "response_characters": len(response_text),
        "trace_id": trace_id,
        "model": settings.gemini_model,
    }
