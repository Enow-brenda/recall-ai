#!/usr/bin/env bash
# Update the running app on the VPS: pull, install, migrate, restart.
# Run as the `recall` user from /srv/recall/app:  ./deploy/deploy.sh [branch]
set -euo pipefail

# A non-interactive SSH session (the CI deploy) does not read the profile that
# puts uv on PATH.
export PATH="$HOME/.local/bin:$PATH"

BRANCH="${1:-dev}"
APP_DIR="$(cd "$(dirname "$0")/.." && pwd)"

echo "==> Updating code ($BRANCH)"
cd "$APP_DIR"
git fetch origin
git checkout "$BRANCH"
git pull --ff-only origin "$BRANCH"

# The web module is built before committing (npm run release in app/web) and
# arrives with git pull, so the server needs no Node.js.
if [ ! -f "$APP_DIR/app/web/dist/index.html" ]; then
  echo "app/web/dist is missing: build it with 'npm run release' in app/web and push." >&2
  exit 1
fi

echo "==> Installing Python packages (uv)"
cd "$APP_DIR"
uv sync --frozen --no-dev

echo "==> Migrating database"
uv run --frozen --no-sync alembic upgrade head
uv run --frozen --no-sync python scripts/seedProviders.py

echo "==> Telegram webhook"
uv run --frozen --no-sync python scripts/setTelegramWebhook.py --if-configured || echo "Telegram webhook not updated (see above)" >&2

echo "==> Restarting"
sudo systemctl restart recall recall-worker
sleep 2
curl -fsS http://127.0.0.1:8000/api/health && echo
echo "==> Done"
