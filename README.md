# Recall

> "Your inbox remembers. You don't have to."

Recall is a chat-based memory layer for your inbox. Ask anything about your email in plain language — *"find the invoice from the design agency"*, *"did I ever get the signed contract?"*, *"what was the link they sent for the meeting?"* — and get a grounded answer backed by sources: the right message, the right document, the right link, pulled from your Gmail.

Recall is not an inbox replacement. It's a lightweight, chat-first search layer that specializes in finding things you know exist but can't locate — and turning what it finds into action.

## Features

- **Conversational semantic search** — natural-language questions answered with embeddings-based (pgvector) search over email content and attachment text; every answer cites its sources
- **Document memory** — attachment text is extracted (PDF/DOCX) and embedded, so you can search *inside* documents, not just filenames
- **Link memory** — every URL in an email body is extracted, deduplicated, and searchable ("send me that shared doc link")
- **Multi-account Gmail** — connect several accounts, toggle them active/inactive, synced by a background worker on sign-in, on request, every 15 minutes, and within seconds of new mail when Gmail push is set up
- **Chat with source cards** — answers render with evidence chips that deep-link back to the message in Gmail
- **Conversation history** — sidebar with past chats, new-chat, load-history, and delete-conversation
- **Usage gating & storage stats** — daily query quota per plan (free/pro) resetting at UTC, plus live counts of emails/attachments/links on the Settings page
- **Smart weak-match handling** — greetings and queries with no relevant matches get honest responses instead of fabricated cited sources (tunable `SEARCH_MIN_SIMILARITY`)
- **Telegram** — link a Telegram chat from Settings; ask Recall questions there (same search, quota and history as the web chat) and get a message when new mail arrives in the categories you choose (Important, Primary, Updates, Social, Promotions, Forums, Newsletters), from people you mark as important, or about your topics (Tech, Events, Football, School, or your own words)
- **Daily digest** — once a day, at the hour you pick in your own time zone, the bot sends a summary of the last 24 hours: an AI note on what needs you, your important mail with links, and how much was newsletters or promotions; `/digest` sends one right away
- **Installable app** — Recall is a PWA: an "Install app" button on the landing page and in the sidebar installs it (or shows the Add to Home Screen steps on iPhone); a service worker keeps the app shell for quick, offline-tolerant starts and never caches the API
- **Push notifications** — important new mail (same choices as Telegram alerts) as a notification on each phone or computer where the user turns it on in Settings; Web Push with VAPID keys
- **Test team and admin panel** — a landing-page form to ask to join the test team; admins (`ADMIN_EMAILS`) get an admin page with users, questions per day and AI tokens (counts only) and can accept requests, which emails the person
- **Commands in the web chat** — the bot's commands work in the web chat too: `/digest` shows the digest with the important emails as source cards, `/digest on|off` and `/alerts on|off` switch the Telegram deliveries, `/help` lists them; typing `/` suggests them
- **One-click unsubscribe** — the *Mailing lists* page groups newsletter senders by inbox; Recall unsubscribes for you when the sender supports RFC 8058 one-click, and otherwise opens the sender's unsubscribe page or email
- **Contact form** — `POST /support` delivers the message to your inbox via Gmail SMTP (rate-limited)
- **Sample-data mode** — the web module can run on built-in sample data for UI work, no database or Google account needed

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2.x, Alembic, psycopg3; dependencies managed with uv |
| Database | PostgreSQL with `pgvector` (HNSW cosine index) |
| Embeddings | Google Gemini (`gemini-embedding-001`) |
| Chat LLM | [OpenRouter](https://openrouter.ai) `openrouter/free` primary, Gemini fallback (fails over per model on daily quota) |
| Auth | Google OAuth 2.0, JWT in an httpOnly same-site cookie |
| Integrations | Gmail API, Gmail SMTP (support form), Telegram Bot API (webhook) |
| Web module (`app/web`) | React 19, Vite 8, TypeScript, Tailwind CSS 4, react-router; English and French; every API response parsed into validated DTO classes |
| Deploy | One FastAPI service on a VPS: `/api` and the web app at `/`, Caddy in front for HTTPS — see [docs/DEPLOY.md](docs/DEPLOY.md) |

The complete database schema and the reasoning behind it live in [docs/DATABASE_DESIGN.md](docs/DATABASE_DESIGN.md). The interactive API docs are at `/api/docs` while the app runs.

## Project Structure

Recall is **one FastAPI project**. The only way into the app is the FastAPI
server: the API lives under `/api` and the web module (React, in `app/web`) is
built into `app/web/dist` and served at `/`.

Every feature is a module holding its own table models, DTOs (what is shown to
the user), repositories (all database access, through model objects), services,
controllers and routes.

```
recall-ai/
├── pyproject.toml, uv.lock     # Python dependencies (uv only)
├── alembic/  alembic.ini       # migrations
├── scripts/                    # seedProviders.py (providers, plans), setTelegramWebhook.py
├── app/
│   ├── main.py                 # createApp(): /api routers + the web app at /
│   ├── core/                   # Settings, Database class, ModelBase, ApiResponseDto,
│   │                           # errors, Gemini client, WebServer, models registry
│   ├── modules/
│   │   ├── auth/               # Google OAuth, sessions, current-user dependency
│   │   ├── users/              # User, Plan; profile, stats, quota, deletion
│   │   ├── accounts/           # Provider, ConnectedAccount, OAuthCredentials
│   │   ├── mail/               # Email, Attachment, Link, Unsubscribe; Gmail sync, embeddings,
│   │   │                       # text extraction, mailing lists and one-click unsubscribe
│   │   ├── chat/               # Conversation, Message; search, LLM, answers with sources
│   │   ├── telegram/           # TelegramLink; bot webhook, linking, important-mail alerts, daily digest
│   │   └── support/            # contact form (SMTP, rate limit)
│   │       (each: models/ dto/ repositories/ services/ controllers/ routes/ as needed)
│   └── web/                    # the web module (React + Vite), built to app/web/dist
│       └── src/
│           ├── api/            # client, json.ts (validation), dto/ (one class per API object),
│           │                   # mock/ (sample data in the server's JSON shape)
│           ├── components/  context/  i18n/  layout/  pages/
├── deploy/                     # Caddyfile, systemd unit, deploy.sh
└── docs/                       # DEPLOY.md, ARCHITECTURE.md, DATABASE_DESIGN.md, API.md
```

**Code conventions:** classes `PascalCase`, functions and methods `camelCase`,
database tables and columns `snake_case`, constants `ALL_CAPS`. Everything stored
in the database has a model; reads and writes go through model objects, never raw
dicts. API JSON stays `snake_case` (it mirrors the columns); the web module turns
it into DTO objects with `camelCase` properties at the edge (`DtoClass.fromJson`),
checking every field, and sends requests as DTO objects (`toJson`). Raw JSON never
reaches a component, and links that are not `http(s)` are dropped.

## Getting Started

### Prerequisites

- [uv](https://docs.astral.sh/uv/) (it installs Python 3.12 for you)
- Node.js 20+
- PostgreSQL with the `pgvector` extension (for a quick local one:
  `podman run -d -p 5432:5432 -e POSTGRES_PASSWORD=recall -e POSTGRES_USER=recall pgvector/pgvector:pg17`)
- A [Gemini API key](https://aistudio.google.com/apikey)
- A Google Cloud OAuth client (Web application) with the Gmail API enabled and the
  redirect URI `http://localhost:8000/api/auth/callback`

### 1. Python app (managed by uv)

Python dependencies live only in `pyproject.toml`, pinned exactly in `uv.lock`.
uv creates `.venv/` and installs Python 3.12 if needed. Use `uv add <package>`
to add a dependency, never pip.

```bash
uv sync                       # from the repo root
cp .env.example .env          # fill it in; every setting is explained there
uv run alembic upgrade head
uv run python scripts/seedProviders.py
uv run uvicorn app.main:app --reload --port 8000
uv run python -m app.worker   # second terminal: runs inbox syncs
```

Run the tests with `uv run pytest` (needs a Postgres with pgvector; set
`TEST_DATABASE_URL`, the `recall_tests` database is recreated on each run).

### 2. Web module

```bash
cd app/web
npm install
npm run dev        # rebuilds app/web/dist on every save
```

Then open **http://localhost:8000** (served by FastAPI) and refresh after a
change. There is no separate web server: the app is only ever served by FastAPI.

Set `VITE_USE_MOCK_API=true` in `app/web/.env.local` to use the sample data
instead of the API.

**The build is not committed.** `app/web/dist` is ignored by git. CI builds
it on every push, and the deploy uploads it to the server, so the server needs
no Node.js.

## API Overview

All endpoints live under `/api`.

| Base path | Endpoints | Purpose |
|---|---|---|
| `/api/health` | GET | Liveness + app/env |
| `/api/auth` | GET `/login`, GET `/callback`, POST `/logout`, GET `/me` | Google sign-in/sign-up, session |
| `/api/accounts` | GET `""`, GET `/providers`, POST `/connect`, POST `/{id}/sync`, PATCH `/{id}/toggle` | Connected Gmail accounts; sync is queued and run by the worker |
| `/api/conversations` | GET, POST, GET `/{id}`, DELETE `/{id}` | Chat history |
| `/api/chat` | POST | Ask a question → grounded answer with sources |
| `/api/users` | GET `/me`, GET `/me/stats`, DELETE `/me` | Profile, usage and storage stats, account deletion |
| `/api/support` | POST | Rate-limited contact form → email |
| `/api/subscriptions` | GET `""`, POST `/unsubscribe` | Mailing-list senders; one-click unsubscribe or the link to finish |
| `/api/telegram` | GET, PATCH, DELETE `""`, POST `/connect`, POST `/webhook` | Telegram link status, alerts and daily-digest settings, one-time link; the webhook is called by Telegram |

## Deployment

See [docs/DEPLOY.md](docs/DEPLOY.md): one VPS, PostgreSQL + pgvector, the
`recall` systemd service and Caddy for HTTPS at `recall.cod-alchemists.dev`.
Updates are `./deploy/deploy.sh dev`.

## Status

- [x] Phase 1 — Foundation: Neon + `pgvector`, schema/migrations, Google OAuth (login + connect flow), Gmail sync, embeddings, semantic search
- [x] Phase 2 — Chat pipeline: attachment/link extraction, LLM answers with source cards, conversation persistence, usage gating, multi-provider LLM (OpenRouter + Gemini fallback)
- [x] Phase 3 — Frontend: chat UI with conversation sidebar, connected-accounts management, Settings (usage/storage stats), pricing
- [x] Redesign — black/white/orange UI, English and French, new logo, landing animations
- [x] Single service — one FastAPI project serving the API and the web module (`app/web`); typed DTOs on both sides; uv; VPS deploy files
- [x] Worker — Postgres job queue and worker process, full-history and incremental Gmail sync, real-time Gmail push, test suite
- [x] Telegram and unsubscribe — Telegram bot (questions + important-mail alerts), mailing-lists page with one-click unsubscribe
- [x] Daily digest — a once-a-day Telegram summary at the user's hour and time zone, with an AI note, important mail and bulk-mail counts; `/digest` command
- [ ] Next — reply drafting, then WhatsApp

## License

Distributed under the [MIT License](LICENSE).