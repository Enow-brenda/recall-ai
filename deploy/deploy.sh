#!/usr/bin/env bash
# Update the running app on the VPS: pull, build, migrate, restart.
# Run as the `recall` user from /srv/recall/app:  ./deploy/deploy.sh [branch]
set -euo pipefail

BRANCH="${1:-dev}"
APP_DIR="$(cd "$(dirname "$0")/.." && pwd)"

echo "==> Updating code ($BRANCH)"
cd "$APP_DIR"
git fetch origin
git checkout "$BRANCH"
git pull --ff-only origin "$BRANCH"

echo "==> Building frontend"
cd "$APP_DIR/frontend"
npm ci
npm run build

echo "==> Installing backend packages"
cd "$APP_DIR/backend"
uv sync --frozen

echo "==> Migrating database"
.venv/bin/alembic upgrade head
.venv/bin/python scripts/seed_providers.py

echo "==> Restarting"
sudo systemctl restart recall
sleep 2
curl -fsS http://127.0.0.1:8000/api/health && echo
echo "==> Done"
