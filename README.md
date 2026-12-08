# Barber Booking

Online booking for a barbershop: a public site, an admin panel and native chat bots for
Telegram, VK and Max, all backed by one Python service. The UI is in Russian.

Clients can book

- a specific barber at a chosen time,
- any free barber at a chosen time,
- the first free slot within a date and time range.

The admin panel manages barbers, service prices per barber level, and shows booking stats.

> Status: project skeleton. Tooling, layers and CI are in place; booking logic comes next.

## Architecture

```mermaid
flowchart LR
    subgraph Clients
        WEB[Booking site]
        ADM[Admin panel]
        TG[Telegram]
        VK[VK]
        MAX[Max]
    end

    subgraph Backend["backend (Python, FastAPI)"]
        API[entrypoints.api]
        BOTS[entrypoints.bots.*]
        APP[application: use cases, ports]
        DOM[domain: booking state machine]
        INF[infrastructure: SQLAlchemy, settings]
    end

    WEB & ADM -->|HTTP /api| API
    TG & VK & MAX --> BOTS
    API & BOTS --> APP
    APP --> DOM
    INF -.implements ports.-> APP
    INF --> PG[(PostgreSQL)]
```

- **Layers** (`domain` → `application` → `infrastructure` → `entrypoints`) are enforced by
  import-linter; domain and application never import FastAPI or SQLAlchemy.
- **One booking core, many channels.** Each bot is an adapter that renders the shared state
  machine with its platform's native controls.
- **No double booking by construction** (next step): a Postgres exclusion constraint on barber + time range.

Decisions are recorded in [`docs/adr`](docs/adr). The visual language is described in
[`docs/design.md`](docs/design.md).

## Repository layout

```
backend/    FastAPI app, domain and bots (uv, SQLAlchemy 2, Alembic)
frontend/   React + TypeScript + Vite: booking site (/) and admin panel (/admin)
docs/       design direction and ADRs
scripts/    repository checks
compose.yaml
```

## Running locally

Requirements: Docker, or Python 3.12 with [uv](https://docs.astral.sh/uv/) and Node 22.

Whole stack in Docker:

```sh
make up        # postgres :5432, backend :8000, site :8080
make down
```

Development servers:

```sh
make install
docker compose up -d postgres
make migrate
cd backend && uv run uvicorn barber.entrypoints.api.app:create_app --factory --reload
cd frontend && npm run dev          # http://localhost:5173, proxies /api to :8000
```

## Quality checks

```sh
make lint       # ruff (all rules), import-linter, eslint, prettier, 300-line module limit
make typecheck  # mypy --strict, tsc
make test       # pytest with coverage (Postgres via testcontainers), vitest
make build      # frontend bundle and Docker images
```

The same checks run in GitHub Actions on every push and pull request, plus a smoke test of the
composed stack. `pre-commit install` enables them as git hooks.
