# Recall

> "Your inbox remembers. You don't have to."

Recall is a chat-based memory layer for your inbox. Ask anything about your email in plain language — *"find the invoice from the design agency"*, *"did I ever get the signed contract?"*, *"what was the link they sent for the meeting?"* — and get a grounded answer backed by sources: the right message, the right document, the right link, pulled from your Gmail.

Recall is not an inbox replacement. It's a lightweight, chat-first search layer that specializes in finding things you know exist but can't locate — and turning what it finds into action.

## Features

- **Conversational semantic search** — natural-language questions answered with embeddings-based (pgvector) search over email content and attachment text; every answer cites its sources
- **Document memory** — attachment text is extracted (PDF/DOCX) and embedded, so you can search *inside* documents, not just filenames
- **Link memory** — every URL in an email body is extracted, deduplicated, and searchable ("send me that shared doc link")
- **Multi-account Gmail** — connect several accounts, toggle them active/inactive, manual or on-login background sync
- **Chat with source cards** — answers render with evidence chips that deep-link back to the message in Gmail
- **Conversation history** — sidebar with past chats, new-chat, load-history, and delete-conversation
- **Usage gating & storage stats** — daily query quota per plan (free/pro) resetting at UTC, plus live counts of emails/attachments/links on the Settings page
- **Smart weak-match handling** — greetings and queries with no relevant matches get honest responses instead of fabricated cited sources (tunable `SEARCH_MIN_SIMILARITY`)
- **Contact form** — `POST /support` delivers the message to your inbox via Gmail SMTP (rate-limited)
- **Mock API mode** — the frontend can run fully against fixture data for UI work without a backend

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.11+, FastAPI, SQLAlchemy 2.x, Alembic, psycopg3 |
| Database | PostgreSQL with `pgvector` (HNSW cosine index) |
| Embeddings | Google Gemini (`gemini-embedding-001`) |
| Chat LLM | [OpenRouter](https://openrouter.ai) `openrouter/free` primary, Gemini fallback (fails over per model on daily quota) |
| Auth | Google OAuth 2.0, JWT in an httpOnly same-site cookie |
| Integrations | Gmail API, Gmail SMTP (support form) |
| Frontend | React 19, Vite 8, TypeScript, Tailwind CSS 4, react-router; English and French |
| Deploy | One service on a VPS: FastAPI serves `/api` and the built frontend, Caddy in front for HTTPS — see [docs/DEPLOY.md](docs/DEPLOY.md) |

The complete database schema and the reasoning behind it live in [docs/DATABASE_DESIGN.md](docs/DATABASE_DESIGN.md). The interactive API docs are at `/api/docs` while the backend runs.

## Project Structure

The backend is split by feature. Each feature folder holds its own table models,
DTOs (what is shown to the user), repositories (all database access, through
model objects), services (logic), controllers and routes.

```
recall/
├── backend/
│   ├── alembic/                  # migrations
│   ├── scripts/seed_providers.py # creates providers and plans (safe to re-run)
│   └── app/
│       ├── main.py               # createApp(): /api routers + frontend serving
│       ├── core/                 # Settings, Database class, ModelBase, ApiResponseDto,
│       │                         # errors, Gemini client, FrontendServer, models registry
│       └── modules/
│           ├── auth/             # Google OAuth, sessions, current-user dependency
│           │   ├── controllers/  dto/  routes/  services/
│           │   ├── constants.py
│           │   └── dependencies.py
│           ├── users/            # User, Plan; profile, stats, quota, deletion
│           │   └── models/  dto/  repositories/  services/  controllers/  routes/
│           ├── accounts/         # Provider, ConnectedAccount, OAuthCredentials
│           ├── mail/             # Email, Attachment, Link; Gmail sync, embeddings, text extraction
│           ├── chat/             # Conversation, Message; search, LLM, answers with sources
│           └── support/          # contact form (SMTP, rate limit)
├── frontend/
│   └── src/
│       ├── api/                  # typed client (+ sample data for UI work)
│       ├── components/           # shared UI, landing animations, dialogs
│       ├── context/              # auth, chat, preferences (theme + language), dialogs
│       ├── i18n/                 # English and French copy, legal pages
│       ├── layout/  pages/
├── deploy/                       # Caddyfile, systemd unit, deploy.sh
└── docs/                         # DEPLOY.md, ARCHITECTURE.md, DATABASE_DESIGN.md, API.md
```

**Code conventions:** classes `PascalCase`, functions and methods `camelCase`,
database tables and columns `snake_case`, constants `ALL_CAPS`. Everything stored
in the database has a model; reads and writes go through model objects, never raw
dicts. JSON field names in the API stay `snake_case` (they mirror the columns).

## Getting Started

### Prerequisites

- Python 3.11+ and [uv](https://docs.astral.sh/uv/)
- Node.js 20+
- PostgreSQL with the `pgvector` extension (for a quick local one:
  `podman run -d -p 5432:5432 -e POSTGRES_PASSWORD=recall -e POSTGRES_USER=recall pgvector/pgvector:pg17`)
- A [Gemini API key](https://aistudio.google.com/apikey)
- A Google Cloud OAuth client (Web application) with the Gmail API enabled and the
  redirect URI `http://localhost:5173/api/auth/callback`

### 1. Backend

```bash
cd backend
uv sync
cp .env.example .env          # fill it in; every setting is explained there
uv run alembic upgrade head
uv run python scripts/seed_providers.py
uv run uvicorn app.main:app --reload --port 8000
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev                   # http://localhost:5173 — /api is proxied to port 8000
```

Set `VITE_USE_MOCK_API=true` in `frontend/.env.local` to work on the UI with
sample data and no backend.

Production build + lint: `npm run build` and `npm run lint`. When `frontend/dist`
exists, the backend also serves the app itself at http://localhost:8000.

## API Overview

All endpoints live under `/api`.

| Base path | Endpoints | Purpose |
|---|---|---|
| `/api/health` | GET | Liveness + app/env |
| `/api/auth` | GET `/login`, GET `/callback`, POST `/logout`, GET `/me` | Google sign-in/sign-up, session |
| `/api/accounts` | GET `""`, GET `/providers`, POST `/connect`, POST `/{id}/sync`, PATCH `/{id}/toggle` | Connected Gmail accounts; sync runs in the background after the response |
| `/api/conversations` | GET, POST, GET `/{id}`, DELETE `/{id}` | Chat history |
| `/api/chat` | POST | Ask a question → grounded answer with sources |
| `/api/users` | GET `/me`, GET `/me/stats`, DELETE `/me` | Profile, usage and storage stats, account deletion |
| `/api/support` | POST | Rate-limited contact form → email |

## Deployment

See [docs/DEPLOY.md](docs/DEPLOY.md): one VPS, PostgreSQL + pgvector, the
`recall` systemd service and Caddy for HTTPS at `recall.cod-alchemists.dev`.
Updates are `./deploy/deploy.sh dev`.

## Status

- [x] Phase 1 — Foundation: Neon + `pgvector`, schema/migrations, Google OAuth (login + connect flow), Gmail sync, embeddings, semantic search
- [x] Phase 2 — Chat pipeline: attachment/link extraction, LLM answers with source cards, conversation persistence, usage gating, multi-provider LLM (OpenRouter + Gemini fallback)
- [x] Phase 3 — Frontend: chat UI with conversation sidebar, connected-accounts management, Settings (usage/storage stats), pricing
- [x] Redesign — black/white/orange UI, English and French, new logo, landing animations
- [x] Single service — FastAPI serves API and frontend; VPS deploy files; feature-module backend
- [ ] Next — background worker and real-time Gmail sync, Telegram, important-mail alerts, unsubscribe

## License

Distributed under the [MIT License](LICENSE).