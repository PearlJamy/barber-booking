#!/usr/bin/env bash
# Ships the current commit to the demo host and (re)starts the stack there.
# Usage: DEPLOY_HOST=user@host [SSH_KEY=~/.ssh/key] deploy/deploy.sh
set -euo pipefail

: "${DEPLOY_HOST:?set DEPLOY_HOST=user@host}"
DEPLOY_DIR=${DEPLOY_DIR:-barber-booking}
SSH=(ssh -o BatchMode=yes ${SSH_KEY:+-i "$SSH_KEY"} "$DEPLOY_HOST")

git archive --format=tar HEAD | "${SSH[@]}" "mkdir -p $DEPLOY_DIR && tar -x -C $DEPLOY_DIR"
"${SSH[@]}" "cd $DEPLOY_DIR && test -f .env && docker compose -f compose.yaml -f deploy/compose.prod.yaml up -d --build --remove-orphans && docker image prune -f >/dev/null"
