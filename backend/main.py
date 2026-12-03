from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from backend.config import get_settings
from backend.database import engine
from backend.routers import applications, traces, spans, events, logs, metrics, test_runs, incidents, diagnoses

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(title="LLMTrace API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def limit_request_size(request: Request, call_next):
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > settings.max_request_body_bytes:
        return JSONResponse(status_code=413, content={"detail": "Request body too large"})
    return await call_next(request)


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception):
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/health")
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        database = "connected"
    except Exception:
        database = "disconnected"
    return {"status": "ok" if database == "connected" else "degraded", "database": database}


api = FastAPI()
app.include_router(applications.router, prefix="/api/v1")
app.include_router(traces.router, prefix="/api/v1")
app.include_router(spans.router, prefix="/api/v1")
app.include_router(events.router, prefix="/api/v1")
app.include_router(logs.router, prefix="/api/v1")
app.include_router(metrics.router, prefix="/api/v1")
app.include_router(test_runs.router, prefix="/api/v1")
app.include_router(incidents.router, prefix="/api/v1")
app.include_router(diagnoses.router, prefix="/api/v1")
