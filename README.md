# LLMTrace

LLMTrace is a local-development foundation for observing LLM applications. It stores application telemetry in PostgreSQL, exposes it through a versioned FastAPI service, and presents selected records and aggregates in a React dashboard.

The project also includes a small Gemini playground for making real model calls during local testing. It is a test harness—not an automatic tracing SDK or a production-ready monitoring service.

## What the application does

An application can register with LLMTrace and send records such as traces, spans, logs, events, metrics, test runs, and incidents. The backend validates and persists those records. The dashboard reads supported records and database-derived metrics through the API.

For the local Gemini playground, the flow is:

```text
Browser prompt
    │
    ▼
Local Gemini playground (FastAPI, port 8001)
    ├── sends prompt to Google Gemini using GEMINI_API_KEY
    ├── receives model response and provider token usage
    └── sends trace and span metadata to LLMTrace API
              │
              ▼
       LLMTrace API (FastAPI, port 8000)
              │ SQLAlchemy / Psycopg
              ▼
       PostgreSQL 17 (Docker, port 5433)
              │
              ▼
       React dashboard (Vite, usually port 5173)
```

The Gemini playground returns the model response to the browser. It saves the trace, spans, timings, token counts, and character counts in LLMTrace—but not the prompt text, response text, or Gemini key.

## Current architecture

### Backend and database

- **FastAPI** provides the health check and REST API under `/api/v1`.
- **Pydantic** validates request and response data. **Pydantic Settings** reads configuration from environment variables and the local `.env` file.
- **SQLAlchemy 2.x** defines ORM models and database access. **Psycopg 3** connects to PostgreSQL.
- **Alembic** applies schema migrations. Production-style schema changes should be made through migrations, not `create_all()` at application startup.
- **PostgreSQL 17** stores UUID-keyed records, timezone-aware timestamps, JSONB fields, constraints, and indexes.
- **Docker Compose** runs PostgreSQL with a persistent named volume, health check, and restart policy. The default host port is `5433`, avoiding a conflict with a local PostgreSQL on `5432`.

### Main data relationships

```text
Application
 ├── Traces
 │    └── Spans (parent/child span relationships)
 ├── Logs ───────── optional Trace
 ├── Events
 ├── Metrics
 ├── Test Runs
 └── Incidents ──── optional Trace
      └── Diagnoses
```

A trace has an internal UUID used by the API and a separate unique `trace_id` value supplied by the telemetry producer. Span endpoints use the trace’s internal UUID.

### Frontend

- **React and TypeScript** provide the dashboard and client-side routes.
- **Vite** runs the development server and builds the frontend.
- **Axios** is centralized in `src/services/dashboardService.ts` for API calls.
- **Recharts** renders dashboard charts; **Tailwind CSS** and the existing CSS implement styling.

The browser normally calls `http://127.0.0.1:8000/api/v1`. Override this with `VITE_API_BASE_URL` when needed.

### Gemini playground

`examples/gemini_playground` is a separate, local-only FastAPI app that serves a small HTML/CSS/JavaScript page. It accepts a prompt in the browser, calls Google’s Gemini `generateContent` API on the server, and submits the resulting trace and spans to the main LLMTrace API.

The API key is read from `.env` by the server; it is never sent to the browser. The playground binds to `127.0.0.1` in the documented command and limits prompts to 4,000 characters. Use non-sensitive test prompts.

## Dashboard status

| Area | Current status |
|---|---|
| Overview | Uses PostgreSQL-backed metric summaries, request trends, applications, and recent traces. |
| Applications | Lists applications from the API; application details include associated traces. Some per-application performance fields are not yet aggregated. |
| Traces | Lists API traces and opens trace details with recorded spans, timing, and token counts. |
| Logs | Reads log records from the API. |
| Metrics | Shows API summary aggregates and request trends. |
| Test Runs | Lists API test-run records. The evaluation engine and detailed scoring are not implemented. |
| Incidents | Lists API incident records. |
| Pipelines | **Still mock UI.** The Gemini test’s real pipeline is represented by trace spans; inspect it under **Traces**. |
| AI Diagnosis | **Still mock UI.** Diagnosis records have API/database foundations, but AI-powered diagnosis is not implemented. |
| Settings | Local presentation preferences only; it is not backed by a workspace settings API. |

Pipelines, AI diagnosis, security detection, and evaluation should not be treated as operational product features yet.

## Technology stack

| Layer | Technologies |
|---|---|
| Backend | Python 3.12+, FastAPI, Pydantic, Pydantic Settings, SQLAlchemy 2.x, Psycopg 3, Alembic, Uvicorn, HTTPX |
| Database | PostgreSQL 17, UUID, JSONB |
| Local infrastructure | Docker Desktop, Docker Compose, persistent PostgreSQL volume |
| Dashboard | React, TypeScript, Vite, Axios, React Router, Recharts, Tailwind CSS, Lucide icons |
| Gemini test app | FastAPI, HTTPX, static HTML/CSS/JavaScript, Google Gemini REST API |
| Tests | Pytest, FastAPI TestClient |

## Repository layout

```text
backend/
  main.py                 Main FastAPI application and health check
  config.py               Environment-based settings
  database.py             SQLAlchemy engine, session, and base class
  models.py               PostgreSQL ORM models and relationships
  schemas.py              Pydantic API schemas
  crud.py                 Shared database helpers and pagination
  routers/                Versioned REST API endpoints
  seed.py                 Explicit development seed command
  gemini_pipeline.py      Terminal-based real Gemini telemetry test

examples/
  gemini_playground/      Local browser-based Gemini test app

alembic/
  env.py                  Migration configuration
  versions/               Database migration revisions

src/
  pages/                  Dashboard routes and page components
  services/               Centralized API client and response mapping
  types/                  Frontend TypeScript data types
  data/mock.ts            Mock data retained for unfinished pages

tests/                    Backend and playground tests
docker-compose.yml        PostgreSQL development service
requirements.txt          Python dependencies
package.json              Frontend dependencies and scripts
```

## REST API overview

OpenAPI documentation is available at `http://127.0.0.1:8000/docs` while the API is running.

| Resource | Endpoints |
|---|---|
| Health | `GET /health` |
| Applications | `POST`, `GET /api/v1/applications`; `GET`, `PATCH`, `DELETE /api/v1/applications/{application_id}` |
| Traces | `POST`, `GET /api/v1/traces`; `GET /api/v1/traces/{trace_id}`; `GET /api/v1/applications/{application_id}/traces` |
| Spans | `POST`, `GET /api/v1/traces/{trace_id}/spans` |
| Events | `POST`, `GET /api/v1/events` |
| Logs | `POST`, `GET /api/v1/logs` |
| Metrics | `POST`, `GET /api/v1/metrics`; `GET /api/v1/metrics/summary` |
| Test runs | `POST`, `GET /api/v1/test-runs`; `GET /api/v1/test-runs/{test_run_id}` |
| Incidents | `POST`, `GET /api/v1/incidents`; `GET`, `PATCH /api/v1/incidents/{incident_id}` |
| Diagnoses | `POST`, `GET /api/v1/diagnoses`; `GET /api/v1/diagnoses/{diagnosis_id}`; `GET /api/v1/incidents/{incident_id}/diagnoses` |

List endpoints support pagination; relevant resources also support filtering. Metrics summary values are aggregated from stored applications and traces. Estimated cost is supplied with trace data; automatic provider-price calculation is not implemented.

## Local development on Windows

Run commands from the repository root (`E:\LLM trace`) so Python settings can load `.env`.

### 1. Configure environment

Copy the example file and edit the local copy:

```powershell
Copy-Item .env.example .env
```

Set a local PostgreSQL password in `.env`. Keep `.env` private; it is ignored by Git. The `DATABASE_URL` credentials and port must match `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_HOST_PORT`.

### 2. Start PostgreSQL

Ensure Docker Desktop is running, then:

```powershell
docker compose up -d postgres
docker compose ps
```

Wait for the container health status to become `healthy`. PostgreSQL data is retained in the named Docker volume across container restarts. Do not remove the volume to stop the service.

### 3. Create Python environment and migrate

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\alembic.exe upgrade head
```

If `.venv` already exists, you can skip its creation. Run migrations after pulling schema changes.

### 4. Start the API

In its own PowerShell window:

```powershell
cd "E:\LLM trace"
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

Check `http://127.0.0.1:8000/health`. If port `8000` is already occupied by the LLMTrace API, do not start a duplicate server.

### 5. Start the dashboard

In another PowerShell window:

```powershell
cd "E:\LLM trace"
npm install
npm run dev
```

Open the local URL Vite prints (usually `http://localhost:5173`).

### 6. Start the optional Gemini playground

Add your Gemini API key to the local `.env` file:

```dotenv
GEMINI_API_KEY=your-key
GEMINI_MODEL=gemini-2.5-flash
```

Do not commit or share the key. Start the playground in another PowerShell window:

```powershell
cd "E:\LLM trace"
.\.venv\Scripts\python.exe -m uvicorn examples.gemini_playground.app:app --host 127.0.0.1 --port 8001 --reload
```

Open `http://127.0.0.1:8001`, enter a non-sensitive prompt, and submit it. The page displays the Gemini reply and provider-reported token counts. Click **Open this trace in LLMTrace dashboard** to inspect the saved trace and spans under **Traces**. Gemini API usage may incur provider charges.

The terminal test is also available:

```powershell
.\.venv\Scripts\python.exe -m backend.gemini_pipeline
```

It asks for a prompt, makes one Gemini call, and records the run. Like the browser playground, it does not store raw prompt/response text.

## Development seed data

Seed records are generated only when explicitly requested; the API does not seed data at startup:

```powershell
.\.venv\Scripts\python.exe -m backend.seed
```

The command skips if sample application data is already present. Seeded rows are marked with `metadata.sample=true` where supported. Metrics aggregate stored trace records, so sample data contributes to dashboard totals.

## Tests and verification

```powershell
.\.venv\Scripts\python.exe -m pytest -q
npm run build
```

The current pytest suite uses the database configured by `DATABASE_URL`; it is not yet isolated into a dedicated test database. It covers API health, application validation/CRUD, and basic playground page/input validation. Do not point it at a production database. Broader PostgreSQL integration coverage is still needed.

## Security and current limitations

- The API and playground commands bind to `127.0.0.1` for local testing. Do not expose them publicly as-is.
- Authentication and authorization are not implemented. This is not a production-ready deployment.
- The Gemini key remains server-side in `.env`; never put it in frontend code or `VITE_*` variables.
- The playground accepts prompt text but does not persist prompt or response contents. Trace and span metadata, timing, character counts, and provider token counts are persisted.
- The project does not yet include a tracing SDK, automatic instrumentation, OpenTelemetry ingestion, a CLI, Redis, Prometheus, or Kubernetes support.
- AI diagnosis, automated security analysis, and the evaluation engine are future work. Their UI must not be interpreted as working AI capabilities.
#   L L M t r a c e  
 