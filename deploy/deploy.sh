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

# The web module is built by CI (GitHub Actions), which uploads it to
# .deploy/web-dist.tar.gz before running this script, so the server needs no Node.js.
WEB_ARCHIVE="$APP_DIR/.deploy/web-dist.tar.gz"
WEB_DIST="$APP_DIR/app/web/dist"
if [ -f "$WEB_ARCHIVE" ]; then
  echo "==> Installing the web build"
  rm -rf "$WEB_DIST.new"
  mkdir -p "$WEB_DIST.new"
  tar -xzf "$WEB_ARCHIVE" -C "$WEB_DIST.new"
  rm -rf "$WEB_DIST.old"
  [ -d "$WEB_DIST" ] && mv "$WEB_DIST" "$WEB_DIST.old"
  mv "$WEB_DIST.new" "$WEB_DIST"
  rm -rf "$WEB_DIST.old" "$WEB_ARCHIVE"
fi
if [ ! -f "$WEB_DIST/index.html" ]; then
  echo "app/web/dist is missing: deploy through CI (push to main), which builds and uploads it." >&2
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
