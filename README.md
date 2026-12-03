# LLMTrace

LLMTrace is a local-development prototype for recording and inspecting telemetry from LLM-backed applications. It provides a FastAPI service, a PostgreSQL data store, and a React dashboard. A separate Gemini playground demonstrates how a real model request can be recorded and viewed.

> **Project status:** Core telemetry ingestion and dashboard views work locally. This is not a production-ready monitoring service: there is no authentication, automatic instrumentation, or production deployment configuration.

## What it does

- Stores applications, traces, spans, logs, events, metrics, test runs, incidents, and diagnosis records.
- Exposes telemetry and summary data through a versioned REST API.
- Displays supported API-backed data in the dashboard.
- Includes a small local Gemini playground and a terminal script for testing a real model call.
- Keeps raw prompts and generated responses out of the LLMTrace database when using the included Gemini examples.

LLMTrace does **not** automatically instrument an application. A producer must send telemetry to the API, or use one of the included Gemini examples.

## Architecture

```mermaid
flowchart LR
    Browser["Browser"]
    Dashboard["React + TypeScript dashboard<br/>Vite :5173"]
    Playground["Gemini playground<br/>FastAPI :8001"]
    Gemini["Google Gemini API"]
    API["LLMTrace REST API<br/>FastAPI :8000"]
    Routers["API routers + Pydantic schemas"]
    ORM["SQLAlchemy ORM + Psycopg"]
    DB[("PostgreSQL 17<br/>Docker :5433")]

    Browser --> Dashboard
    Dashboard -->|"Read dashboard data"| API
    Browser -->|"Prompt / response"| Playground
    Playground -->|"Generate content"| Gemini
    Playground -->|"Create application, trace and spans"| API
    API --> Routers --> ORM --> DB
```

### Request and trace flow

1. The dashboard requests applications, traces, logs, metrics, test runs, or incidents from the LLMTrace API.
2. FastAPI validates incoming and outgoing data with Pydantic schemas.
3. API routers use SQLAlchemy sessions to read and write records in PostgreSQL.
4. For a Gemini test, the local playground sends the prompt to Gemini using the server-side `GEMINI_API_KEY`.
5. The playground records a trace and spans through the LLMTrace API, then returns the model response and usage information to the browser.
6. Open **Traces** in the dashboard to inspect the recorded run and its spans.

The Gemini playground records timings, token counts, character counts, status, model, and trace/span metadata. It does not store the prompt or response text in PostgreSQL. The prompt is still sent to Google Gemini to generate the response.

### Data model

```text
Application
├── Trace
│   └── Span (spans can have parent/child relationships)
├── Log (may reference a Trace)
├── Event
├── Metric
├── TestRun
└── Incident (may reference a Trace)
    └── Diagnosis
```

Each trace has an internal UUID (`id`) used by API relationships and a separate producer-supplied `trace_id`. Span records refer to the trace's internal UUID.

Application request statistics are computed from its traces:

- **Requests:** number of traces.
- **Average latency:** average of recorded trace durations; traces without a duration are excluded from the average.
- **Error rate:** percentage of traces whose status is `error`.

## Technology

| Area | Technologies |
|---|---|
| Dashboard | React 19, TypeScript, Vite, React Router, Axios, Recharts, Tailwind CSS, Lucide |
| API | Python, FastAPI, Pydantic, Pydantic Settings, Uvicorn |
| Persistence | SQLAlchemy 2, Psycopg 3, PostgreSQL 17, JSONB |
| Schema management | Alembic |
| Local infrastructure | Docker Compose |
| Gemini example | FastAPI, HTTPX, Google Gemini REST API, HTML/CSS/JavaScript |
| Tests | Pytest, FastAPI TestClient |

## Dashboard status

| Page | Status |
|---|---|
| Overview | Reads live summary metrics, request trends, applications, and recent traces. |
| Applications | Lists applications with request count, average latency, and error rate; details show recent traces. |
| Traces | Lists traces and shows trace details and spans. |
| Logs | Reads log records from the API. |
| Metrics | Reads metric summary and trend data from the API. |
| Test Runs | Lists recorded test-run data. There is no evaluation or scoring engine yet. |
| Incidents | Lists recorded incident data. |
| Pipelines | Mock/demo UI; it is not connected to live pipeline records. |
| AI Diagnosis | Mock/demo UI; the API can store diagnosis records but does not generate AI diagnoses. |
| Settings | Local presentation preferences; there is no settings API. |

The included Gemini pipeline is represented by trace spans. Find its run on the **Traces** page, not the mock **Pipelines** page.

## Repository layout

```text
backend/
  main.py                  Main FastAPI application and health check
  config.py                Environment and .env settings
  database.py              SQLAlchemy engine, session factory, and base class
  models.py                Database models and relationships
  schemas.py               Pydantic request and response schemas
  crud.py                  Shared database helpers and pagination
  routers/                 Versioned API endpoints
  seed.py                  Optional development sample data
  gemini_pipeline.py       Terminal Gemini test and telemetry recording

examples/
  gemini_playground/
    app.py                 Local playground API and static page route
    index.html             Playground UI

alembic/
  versions/                Database schema revisions

src/
  components/              Shared dashboard layout/components
  pages/                   Dashboard routes and page components
  services/                API client and backend-to-UI mapping
  data/mock.ts             Demo data for unfinished pages
  types/                   Dashboard TypeScript types

tests/                     Backend and playground tests
scripts/start-local.ps1    One-command Windows local startup
docker-compose.yml         Local PostgreSQL service
requirements.txt           Python dependencies
package.json               Frontend dependencies and scripts
.env.example               Local environment variable template
```

## Local setup (Windows PowerShell)

Run commands from the repository root (`E:\LLM trace`). The backend reads `.env` relative to the current working directory.

### One-command local startup

For regular local testing, run this single command from the repository root:

```powershell
powershell.exe -ExecutionPolicy Bypass -File .\scripts\start-local.ps1
```

The script creates `.env` from `.env.example` if needed, installs Python and JavaScript dependencies when their environments are missing, starts PostgreSQL, waits for it to become healthy, applies migrations, and opens separate terminals for the API, dashboard, and Gemini playground. It waits for the services to respond and opens the dashboard and playground in your browser.

If `.env` is created for you, review its development database password. Add `GEMINI_API_KEY` to `.env` to make real Gemini requests; the script never sends a prompt automatically. If ports `8000`, `8001`, or `5173` are occupied, it reports the port and process rather than stopping anything. Press **Ctrl+C** in each service terminal to stop the services; PostgreSQL remains running.

### Manual setup

Use the steps below when setting up the project for the first time, or when you want to run individual services yourself.

### 1. Configure environment variables

Create a local `.env` file from the template:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and set a development database password. Keep the following values consistent:

- `POSTGRES_DB`, `POSTGRES_USER`, and `POSTGRES_PASSWORD` configure the Docker database.
- `DATABASE_URL` must use the same database name, user, password, and host port.
- `POSTGRES_HOST_PORT` defaults to `5433`, so it can coexist with a local PostgreSQL using `5432`.
- `CORS_ORIGINS` should include the dashboard's local origin if you change its port.
- `GEMINI_API_KEY` is only needed for Gemini tests.

Do not commit `.env` or put provider secrets in frontend variables such as `VITE_*`.

### 2. Start PostgreSQL

Start Docker Desktop, then run:

```powershell
docker compose up -d postgres
docker compose ps
```

Wait until the `postgres` service reports `healthy`.

### 3. Install Python dependencies and apply migrations

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\alembic.exe upgrade head
```

Skip virtual-environment creation if `.venv` already exists. Run the migration command after pulling schema changes.

### 4. Start the API

Open a PowerShell window at the repository root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

Check the database-backed health endpoint at `http://127.0.0.1:8000/health`. Interactive API documentation is at `http://127.0.0.1:8000/docs`.

### 5. Start the dashboard

In another PowerShell window:

```powershell
npm install
npm run dev
```

Open the Vite URL printed in the terminal, usually `http://localhost:5173`.

### 6. Optional: try a real Gemini request

Add your key to `.env`:

```dotenv
GEMINI_API_KEY=your-key
GEMINI_MODEL=gemini-2.5-flash
```

Start the browser playground in another terminal:

```powershell
.\.venv\Scripts\python.exe -m uvicorn examples.gemini_playground.app:app --host 127.0.0.1 --port 8001 --reload
```

Open `http://127.0.0.1:8001`, enter a non-sensitive prompt, and submit it. The page shows the response and provider-reported token counts. Use **Open this trace in LLMTrace dashboard** to inspect the trace, or go to **Traces** at `http://localhost:5173/traces`.

The terminal alternative prompts for input and records a run:

```powershell
.\.venv\Scripts\python.exe -m backend.gemini_pipeline
```

Gemini requests may incur provider charges. Use test prompts that do not contain sensitive data.

### Optional: add development sample data

With the database running and migrated, seed sample records explicitly:

```powershell
.\.venv\Scripts\python.exe -m backend.seed
```

The API does not seed data at startup. The seed command skips if sample application data is already present; seeded data is marked with `metadata.sample=true` where supported.

## API reference

The interactive OpenAPI page is available at `http://127.0.0.1:8000/docs` while the API is running. API resources are under `/api/v1`.

| Resource | Main endpoints |
|---|---|
| Health | `GET /health` |
| Applications | `GET`, `POST /api/v1/applications`; `GET`, `PATCH`, `DELETE /api/v1/applications/{application_id}` |
| Traces | `GET`, `POST /api/v1/traces`; `GET /api/v1/traces/{trace_id}`; `GET /api/v1/applications/{application_id}/traces` |
| Spans | `GET`, `POST /api/v1/traces/{trace_id}/spans` |
| Logs | `GET`, `POST /api/v1/logs` |
| Events | `GET`, `POST /api/v1/events` |
| Metrics | `GET`, `POST /api/v1/metrics`; `GET /api/v1/metrics/summary` |
| Test runs | `GET`, `POST /api/v1/test-runs`; `GET /api/v1/test-runs/{test_run_id}` |
| Incidents | `GET`, `POST /api/v1/incidents`; `GET`, `PATCH /api/v1/incidents/{incident_id}` |
| Diagnoses | `GET`, `POST /api/v1/diagnoses`; `GET /api/v1/diagnoses/{diagnosis_id}`; `GET /api/v1/incidents/{incident_id}/diagnoses` |

List endpoints return paginated results. Some resources support filters; the Swagger UI documents the accepted query parameters and request schemas.

## Tests and build

Run backend tests:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Build and type-check the frontend:

```powershell
npm run build
```

The backend tests use the database configured by `DATABASE_URL`. Run them against a local development/test database, never a production database. Tests create temporary records and clean up where applicable.

## Configuration reference

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | SQLAlchemy PostgreSQL connection string used by the API, migrations, and tests. |
| `POSTGRES_DB` | Database name used by Docker Compose. |
| `POSTGRES_USER` | Database user used by Docker Compose. |
| `POSTGRES_PASSWORD` | Development database password used by Docker Compose. |
| `POSTGRES_HOST_PORT` | Host port mapped to PostgreSQL's container port; defaults to `5433`. |
| `CORS_ORIGINS` | JSON array of allowed browser origins for the API. |
| `GEMINI_API_KEY` | Server-side key used only by the Gemini examples. |
| `GEMINI_MODEL` | Gemini model name; defaults to `gemini-2.5-flash`. |
| `VITE_API_BASE_URL` | Optional dashboard API URL; defaults to `http://127.0.0.1:8000/api/v1`. |

## Troubleshooting

### Uvicorn reports `WinError 10013` on port 8000

The port may already be held by another API process. Check the listener:

```powershell
Get-NetTCPConnection -State Listen -LocalPort 8000 -ErrorAction SilentlyContinue |
  Select-Object LocalAddress, LocalPort, OwningProcess
```

Inspect the reported PID before stopping anything:

```powershell
Get-Process -Id <PID>
```

Stop it only if it is the old LLMTrace Uvicorn process. Then restart the API command above. If no process is listening, Windows may be reserving the port; try another available port and update `VITE_API_BASE_URL` and `CORS_ORIGINS` to match.

### Dashboard cannot reach the API

- Confirm the API is running and `http://127.0.0.1:8000/health` responds.
- Confirm `.env` has the correct `DATABASE_URL` and that the PostgreSQL container is healthy.
- Restart the API after changing `.env` or backend code.
- If you changed the API port, configure the dashboard's `VITE_API_BASE_URL` and backend `CORS_ORIGINS`, then restart both development servers.

## Security and scope

- The API and playground examples bind to loopback addresses for local use. Do not expose them publicly as-is.
- Authentication and authorization are not implemented.
- Keep `.env` private. The Gemini key is read by the server and must never be embedded in the dashboard.
- Prompts are sent to Google Gemini when using the playground. LLMTrace persists telemetry metadata and counts, not prompt or response text.
- There is no automatic tracing SDK, OpenTelemetry ingestion, provider cost calculator, evaluation engine, AI diagnosis engine, or automated security analysis yet.
- PostgreSQL is the source of truth for API-backed dashboard data; some unfinished pages still display mock data.
