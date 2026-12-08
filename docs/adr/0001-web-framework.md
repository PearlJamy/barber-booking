# 0001. FastAPI as the web framework

Status: accepted, 2026-12-08

## Context

One Python backend serves the public booking site, the admin panel and three chat bots
(Telegram, VK, Max). The bots and the API share one booking core, so the HTTP layer is a thin
entrypoint. Candidates: FastAPI and Litestar.

## Decision

FastAPI.

- The framework only touches `barber.entrypoints.api`; domain and application code are
  framework-free (enforced by import-linter), so the choice is cheap to revisit.
- Pydantic v2 models double as the OpenAPI contract for the frontend; the generated schema is
  good enough to derive a typed client later.
- `Depends` covers the DI we need (session, current admin, ports) without a container.
- Largest ecosystem and hiring pool: testing recipes, auth libraries and bot frameworks
  (aiogram, vkbottle) sit next to it in most production codebases, which matters for a
  project that others should be able to pick up quickly.

Litestar was the close second: built-in DI, a first-class SQLAlchemy plugin, msgspec
serialization and class-based controllers. We give those up because none of them is needed at
this size, and the smaller community makes answers and examples harder to find.

## Consequences

- Request/response schemas are Pydantic models living in `entrypoints/api`; domain objects are
  plain dataclasses and are mapped explicitly.
- Unit tests use `TestClient` with fakes injected via app state or dependency overrides; database
  tests use a real Postgres through testcontainers.
