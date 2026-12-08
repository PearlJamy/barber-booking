#!/usr/bin/env bash
# Ships the current commit to the demo host and rebuilds the stack there in the background.
# Usage: DEPLOY_HOST=user@host [SSH_KEY=~/.ssh/key] deploy/deploy.sh
set -euo pipefail

: "${DEPLOY_HOST:?set DEPLOY_HOST=user@host}"
DEPLOY_DIR=${DEPLOY_DIR:-barber-booking}
SSH_OPTS=(-o BatchMode=yes ${SSH_KEY:+-i "$SSH_KEY"})
ARCHIVE=$(mktemp --suffix=.tgz)
trap 'rm -f "$ARCHIVE"' EXIT

git archive --format=tar.gz -o "$ARCHIVE" HEAD
scp -q "${SSH_OPTS[@]}" "$ARCHIVE" "$DEPLOY_HOST:/tmp/$DEPLOY_DIR.tgz"
ssh "${SSH_OPTS[@]}" "$DEPLOY_HOST" bash -s -- "$DEPLOY_DIR" <<'REMOTE'
set -euo pipefail
cd "$HOME/$1"
test -f .env || { echo ".env is missing in ~/$1" >&2; exit 1; }
tar -xzf "/tmp/$1.tgz" && rm "/tmp/$1.tgz"
setsid nohup docker compose -p "$1" -f compose.yaml -f deploy/compose.prod.yaml \
  up -d --build --remove-orphans >deploy.log 2>&1 </dev/null &
echo "building on the host; follow with: tail -f ~/$1/deploy.log"
REMOTE
