# Deploying Recall on a VPS

Recall runs as **one service**: FastAPI serves the API under `/api` and the web
module (`app/web`, built to `app/web/dist`) for every other path.

The web module is built by CI (GitHub Actions) and uploaded to the server on
each deploy, so the server needs Python (via uv), PostgreSQL and Caddy, but
**no Node.js**. Caddy sits in front for HTTPS.

```
browser ──HTTPS──▶ Caddy (recall.cod-alchemists.dev) ──▶ uvicorn 127.0.0.1:8000
                                                          ├─ /api/*  → API
                                                          └─ /*      → app/web/dist
```

These steps assume Ubuntu 24.04 and a DNS **A record** for
`recall.cod-alchemists.dev` pointing at the VPS. Commands run as a sudo user
unless noted.

## 1. System packages

```bash
sudo apt update
sudo apt install -y git curl postgresql postgresql-16-pgvector debian-keyring debian-archive-keyring apt-transport-https
# Caddy
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | sudo tee /etc/apt/sources.list.d/caddy-stable.list
sudo apt update && sudo apt install -y caddy
```

## 2. Database

```bash
sudo -u postgres psql -c "CREATE USER recall WITH PASSWORD 'CHOOSE-A-PASSWORD';"
sudo -u postgres psql -c "CREATE DATABASE recall OWNER recall;"
sudo -u postgres psql -d recall -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

Back it up regularly, for example a nightly `pg_dump recall | gzip > /var/backups/recall-$(date +%F).sql.gz`.

## 3. App user and code

```bash
sudo useradd --system --create-home --home-dir /srv/recall --shell /bin/bash recall
sudo -iu recall
git clone https://github.com/Enow-brenda/recall-ai.git /srv/recall/app
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Then, still as `recall`, create `/srv/recall/app/.env` from `.env.example`:

- `ENVIRONMENT=production`
- `PUBLIC_URL=https://recall.cod-alchemists.dev`
- `DATABASE_URL=postgresql+psycopg://recall:CHOOSE-A-PASSWORD@127.0.0.1:5432/recall`
- `JWT_SECRET`, `GEMINI_API_KEY`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, SMTP settings

## 4. Google OAuth

In the Google Cloud console, on the OAuth client, add the authorized redirect URI:

```
https://recall.cod-alchemists.dev/api/auth/callback
```

Also set the consent screen's home page, privacy policy and terms links to
`https://recall.cod-alchemists.dev`, `/privacy` and `/terms`.

## 5. First build, service and HTTPS

```bash
# as recall
cd /srv/recall/app && ./deploy/deploy.sh dev    # builds, migrates, seeds; the restart step needs the service below

# as your sudo user
sudo cp /srv/recall/app/deploy/recall.service /etc/systemd/system/recall.service
sudo cp /srv/recall/app/deploy/recall-worker.service /etc/systemd/system/recall-worker.service
sudo systemctl daemon-reload && sudo systemctl enable --now recall recall-worker
sudo cp /srv/recall/app/deploy/Caddyfile /etc/caddy/Caddyfile && sudo systemctl reload caddy
```

Two services run: `recall` (the web app and API) and `recall-worker` (syncs
inboxes from the job queue and re-syncs every active inbox every
`SYNC_INTERVAL_MINUTES`, 15 by default). Both read the same `.env`.

Let the `recall` user restart its own services without a password:

```bash
echo 'recall ALL=(root) NOPASSWD: /usr/bin/systemctl restart recall recall-worker' | sudo tee /etc/sudoers.d/recall
```

Check: `curl https://recall.cod-alchemists.dev/api/health`

## 6. Updating

```bash
sudo -iu recall
cd /srv/recall/app && ./deploy/deploy.sh dev
```

Logs: `journalctl -u recall -u recall-worker -f`

### Automatic deploys (GitHub Actions)

`.github/workflows/ci.yml` builds the web module (lint, type check, build) and
runs the backend tests (against Postgres + pgvector) on every push and pull
request. When both pass on a push to `main`, it uploads the web build to
`.deploy/web-dist.tar.gz` on the server, pulls `main` and runs
`./deploy/deploy.sh main`, which installs the build into `app/web/dist`.
Deploys never overlap, and a failing test stops the deploy.

Pull requests into `main` merge themselves once the web build and the backend
tests pass, and that merge then deploys. Drafts, pull requests from forks and
pull requests labelled `no-auto-merge` are left for a person to merge.

It needs these repository secrets (Settings > Secrets and variables > Actions):

| Secret | Value |
|---|---|
| `DEPLOY_SSH_KEY` | private key of a dedicated deploy key pair; its public half goes in the server user's `~/.ssh/authorized_keys` |
| `DEPLOY_HOST` | the server's address |
| `DEPLOY_USER` | the SSH user that owns the app checkout |
| `DEPLOY_PATH` | optional: the app checkout, absolute or relative to that user's home (default `recall`) |
| `DEPLOY_KNOWN_HOSTS` | optional: output of `ssh-keyscan <host>`, to pin the host key |

That user must be able to `git pull` the repository and run
`sudo systemctl restart recall recall-worker` without a password.

## 7. Real-time Gmail (optional)

Without this, new mail shows up at the next periodic sync (every
`SYNC_INTERVAL_MINUTES`). With it, Gmail tells Recall about new mail within
seconds through Google Cloud Pub/Sub. Use the same Google Cloud project as the
OAuth client.

```bash
PROJECT=your-project-id
TOKEN=$(openssl rand -hex 24)     # keep it: it goes in .env below

gcloud services enable pubsub.googleapis.com gmail.googleapis.com --project $PROJECT
gcloud pubsub topics create recall-gmail --project $PROJECT
# Gmail publishes as this Google-owned service account
gcloud pubsub topics add-iam-policy-binding recall-gmail --project $PROJECT \
  --member=serviceAccount:gmail-api-push@system.gserviceaccount.com --role=roles/pubsub.publisher
gcloud pubsub subscriptions create recall-gmail-push --project $PROJECT --topic recall-gmail \
  --push-endpoint="https://recall.cod-alchemists.dev/api/mail/gmail/push?token=$TOKEN" \
  --ack-deadline=30
```

Then in `/srv/recall/app/.env`:

```
GMAIL_PUBSUB_TOPIC=projects/your-project-id/topics/recall-gmail
GMAIL_PUSH_TOKEN=<the TOKEN above>
```

and `sudo systemctl restart recall recall-worker`. The worker starts a Gmail
watch on every active inbox within `SYNC_INTERVAL_MINUTES` (new sign-ins right
away) and renews each one a day before its 7-day expiry. A push only queues a
sync; the worker reads what changed from Gmail's history, so a lost or
repeated notification costs nothing.

## 8. Telegram (optional)

Lets people ask Recall from Telegram and get a message when important mail
arrives. Telegram only calls HTTPS addresses, so this needs the production
`PUBLIC_URL`.

1. In Telegram, talk to [@BotFather](https://t.me/BotFather): `/newbot`, pick a
   name and a username ending in `bot`. It gives you a token.
2. Add to `/srv/recall/app/.env`:

   ```
   TELEGRAM_BOT_TOKEN=<the token from BotFather>
   TELEGRAM_BOT_USERNAME=<the bot's username, without @>
   TELEGRAM_WEBHOOK_SECRET=<openssl rand -hex 24>
   ```

3. Register the webhook and the command menu, then restart:

   ```bash
   uv run python scripts/setTelegramWebhook.py
   sudo systemctl restart recall recall-worker
   ```

   `deploy/deploy.sh` re-registers it on every deploy, so later changes to the
   secret or the address are picked up automatically.

Each user then opens **Settings → Telegram → Connect Telegram**, which opens
the bot with a one-time link (valid 15 minutes). Questions sent to the bot use
the same search, quota and conversation history as the web chat (`/new` starts
a new conversation). Alerts are sent by the worker after an incremental sync,
for new inbox mail in the categories each user picks in Settings (Important,
Primary, Updates, Social, Promotions, Forums, Newsletters; default Important),
or from the people and about the topics (Tech, Events, Football, School, or
their own words) they mark as important,
never for senders that failed DKIM/SPF; the first full sync of an inbox never
alerts.

## Local development

```bash
# terminal 1 — a Postgres with pgvector running, then from the repo root:
uv sync && cp .env.example .env          # PUBLIC_URL=http://localhost:8000
uv run alembic upgrade head && uv run python scripts/seedProviders.py
uv run uvicorn app.main:app --reload --port 8000

# terminal 2 — the worker (inbox syncs)
uv run python -m app.worker

# terminal 3 — rebuild the web module on every save
cd app/web && npm install && npm run dev
```

`app/web/dist` is not committed: CI builds it on every push and the deploy
uploads it.

Open http://localhost:8000 — FastAPI serves both the app and the API, exactly
like production. For Google sign-in locally, add
`http://localhost:8000/api/auth/callback` as a redirect URI on the OAuth client.

## 9. Admin panel and push notifications (optional)

**Admin panel.** List the admins in `/srv/recall/app/.env`, then restart:

```
ADMIN_EMAILS=you@example.com,teammate@example.com
```

Those users see **Admin** in the sidebar (`/admin`): users, questions per day,
AI tokens (counts only, never message content) and the test-team requests
sent from the landing page. Accepting a request emails the person through the
SMTP settings used by the contact form. While the Google OAuth app is in
testing mode, also add their address under **Test users** on the OAuth consent
screen in Google Cloud Console, or Google will not let them sign in.

**Push notifications.** Generate a key pair once and add it to `.env`:

```bash
uv run python scripts/generateVapidKeys.py   # prints VAPID_PUBLIC_KEY, VAPID_PRIVATE_KEY, VAPID_SUBJECT
sudo systemctl restart recall recall-worker
```

Set `VAPID_SUBJECT` to a `mailto:` address you read. Keep the keys: changing
them silently stops every device that already subscribed. Each user then turns
on **Settings → Notifications** on each browser or installed app. On iPhone and
iPad, push only works from the installed app (iOS 16.4+).
