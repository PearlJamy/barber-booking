# Barber Booking

Online booking for a barbershop: a public site, an admin panel and native chat bots for
Telegram, VK and Max, all backed by one Python service. The UI is in Russian.

**Live demo:** https://barber.109-235-67-14.sslip.io · admin panel:
https://barber.109-235-67-14.sslip.io/admin · Telegram bot:
[@barber_book_app](https://t.me/barber_book_app)

| Login | Password | Role |
|-------|----------|------|
| `owner` | `owner-demo` | owner: everything |
| `admin` | `admin-demo` | administrator: journal, schedules, stats |
| `artem` | `barber-demo` | barber: own journal only |

The demo shows the SMS code on screen instead of sending it, and its data is reloaded every day.

| Booking site | Admin journal |
|---|---|
| ![Booking site](docs/screenshots/site.png) | ![Journal](docs/screenshots/admin-journal.png) |
| ![Nearest window](docs/screenshots/site-nearest.png) | ![Statistics](docs/screenshots/admin-stats.png) |

## What it does

Clients book in three ways (ADR [0003](docs/adr/0003-booking-modes-and-assignment.md)):

- a specific barber at a chosen time;
- any free barber at a chosen time — the server assigns the least loaded one, with fair rotation
  on ties (a pluggable strategy);
- the first free slot within a date range and part of the day.

One client across all channels, recognised by a verified phone number. Clients see, cancel and
reschedule their bookings up to 2 hours before the start; reminders arrive 24 h and 2 h before in
the client's messenger.

The admin panel has a day journal (barbers × time), visit outcomes, front-desk bookings, weekly
schedules with days off, vacations and breaks, prices by barber level with per-barber overrides,
and statistics: revenue, utilisation, no-shows, channels, top services, new vs returning clients.
Roles: owner, administrator, barber.

Double booking is impossible by construction: Postgres rejects overlapping bookings with an
exclusion constraint, and a test fires parallel requests at one slot
(ADR [0004](docs/adr/0004-double-booking.md)).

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
        WRK[entrypoints.worker]
        DLG[application.dialog]
        APP[application: use cases, ports]
        DOM[domain: rules, schedules, pricing]
        INF[infrastructure: SQLAlchemy, messengers]
    end

    WEB & ADM -->|HTTP /api| API
    TG & VK & MAX <--> BOTS
    BOTS --> DLG --> APP
    API & WRK --> APP
    APP --> DOM
    INF -.implements ports.-> APP
    INF --> PG[(PostgreSQL)]
```

- **Layers** (`domain` → `application` → `infrastructure` → `entrypoints`) are enforced by
  import-linter; domain and application never import FastAPI or SQLAlchemy
  (ADR [0002](docs/adr/0002-layered-architecture.md)).
- **One dialog, many messengers.** The bots share a platform-neutral dialog engine; each platform
  adds only parsing and rendering (ADR [0008](docs/adr/0008-chat-bots.md)).
- **Transactional outbox** for reminders, delivered by a worker with retries
  (ADR [0005](docs/adr/0005-clients-and-policies.md)).
- **Extension points** for prepayment, reviews and a waitlist
  (ADR [0007](docs/adr/0007-extension-points.md)).

All decisions are in [`docs/adr`](docs/adr); the visual language is in
[`docs/design.md`](docs/design.md).

## Repository layout

```
backend/    FastAPI API, bots, worker; domain, use cases, SQLAlchemy (uv, Alembic)
frontend/   React + TypeScript + Vite: booking site (/) and admin panel (/admin)
deploy/     production compose overlay, Caddyfile, deploy script
docs/       design direction, ADRs, screenshots
scripts/    repository checks
```

## Running locally

Requirements: Docker, or Python 3.12 with [uv](https://docs.astral.sh/uv/) and Node 22.

```sh
make up        # postgres, API with demo data, worker, bots, site on http://localhost:8080
make down
```

Bots start when their tokens are set (`TELEGRAM_BOT_TOKEN`, `VK_BOT_TOKEN` + `VK_GROUP_ID`,
`MAX_BOT_TOKEN`, see [`.env.example`](.env.example)); without them they exit and everything
else works.

Development servers:

```sh
make install
docker compose up -d postgres
make migrate
cd backend && uv run python -m barber.entrypoints.cli seed
cd backend && uv run uvicorn barber.entrypoints.api.app:create_app --factory --reload
cd frontend && npm run dev          # http://localhost:5173, proxies /api to :8000
```

## Quality checks

```sh
make lint       # ruff (all rules), import-linter, eslint, prettier, 300-line module limit
make typecheck  # mypy --strict, tsc
make test       # pytest on real Postgres (testcontainers), vitest with MSW
make build      # frontend bundle and Docker images
```

GitHub Actions runs the same checks on every pull request, builds the images, validates the
production overlay and smoke-tests the composed stack.

## Deployment

```sh
DEPLOY_HOST=user@host SSH_KEY=~/.ssh/key deploy/deploy.sh
```

The host needs Docker and a `.env` with `SITE_DOMAIN`, `POSTGRES_PASSWORD`,
`BARBER_SECRET_KEY` and optional bot tokens. By default the host's own reverse proxy
terminates TLS and forwards to the frontend on `127.0.0.1:18086` (`FRONTEND_PORT` changes it).
To let the stack's bundled Caddy obtain the certificate instead, add `COMPOSE_PROFILES=own-caddy`
to `.env` (ADR [0009](docs/adr/0009-deployment.md)).
