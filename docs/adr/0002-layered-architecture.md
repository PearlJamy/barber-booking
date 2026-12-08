# 0002. Layers and one booking core for all channels

Status: accepted, 2026-12-08

## Decision

`backend/src/barber` is split into four layers, checked by import-linter on every commit:

| Layer | May import | Holds |
|-------|-----------|-------|
| `entrypoints` (api, bots/telegram, bots/vk, bots/max) | everything below | HTTP routes, bot handlers, wiring |
| `infrastructure` | application, domain | SQLAlchemy models and repositories, settings, external clients |
| `application` | domain | use cases and ports (`Protocol`s) |
| `domain` | nothing | entities, value objects, booking state machine |

Entrypoints are independent of each other. Each bot is an adapter that renders the same
booking state machine in its own platform's idiom (keyboards, inline buttons, message edits).

Double booking is prevented by Postgres itself: an exclusion constraint over
`(barber_id, tstzrange(start, end))` using `btree_gist` (the extension is enabled in the first
migration). Application-level checks only produce friendlier errors.
