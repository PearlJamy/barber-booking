# 0009. Demo deployment: one host, Docker Compose, Caddy

Status: accepted, 2026-12-08

- The stack is `compose.yaml` plus the `deploy/compose.prod.yaml` overlay: Postgres, API,
  reminder worker, three bots, the static site behind nginx, and Caddy as the only service with
  published ports (80/443, automatic Let's Encrypt certificates).
- The demo host name comes from sslip.io (`barber.<ip-with-dashes>.sslip.io`), so no DNS setup is
  needed; a real domain is one variable (`SITE_DOMAIN`).
- The API container applies migrations and loads demo data on start when `BARBER_DEMO_MODE` is on;
  a `demo-reset` service reloads it daily, so the statistics always cover the last two months.
- Secrets live in `.env` on the host (mode 600), never in the repository. Bots start only for
  the tokens that are present.
- `deploy/deploy.sh` ships `git archive HEAD` to the host and builds there. CI builds the
  images, validates the production overlay and smoke-tests the composed stack on every change.
