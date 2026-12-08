#!/bin/sh
# The API container owns migrations and the demo seed; other roles just run their command.
set -e
if [ "$1" = "uvicorn" ]; then
  alembic upgrade head
  python -m barber.entrypoints.cli seed --demo-only
fi
exec "$@"
