# Recall — API Reference

> **Out of date (December 2026):** the backend now lives in feature modules (`app/modules/<feature>/`), every endpoint is under `/api`, and one FastAPI service serves the API and the frontend from the same domain — no Netlify, no `APP_ORIGIN`, no cross-site cookies. See the README's *Project Structure* and [DEPLOY.md](DEPLOY.md). The flows described below are otherwise unchanged.

Base URL: `http://localhost:8000` (dev). Interactive spec lives at
`/docs` (Swagger) — this page is the human summary.

All endpoints except `/health`, `/auth/login`, `/auth/callback` and
`/support` require an authenticated session: the `recall_token` httpOnly JWT
cookie set by `/auth/callback`.

## Response envelope

Every endpoint returns the same `ApiResponse` shape:

```json
{
  "success": true,
  "status_code": 200,
  "message": "…",
  "data": { },
  "errors": null,
  "pagination": null
}
```

Errors use `success: false` with a 4xx/5xx `status_code` and a human-readable
`message` (e.g. quota: 429 "Daily query limit reached" style message).

---

## Health

### `GET /health`

No auth. Returns `{ "status": "ok", "app": "Recall API", "environment": "dev" }`.

---

## Auth

### `GET /auth/login`

Starts Google OAuth. Sets `oauth_state`/`oauth_intent` cookies (10 min) and
302-redirects to Google's consent screen.

### `GET /auth/callback?code=…&state=…`

Completes OAuth. Verifies the state cookie, upserts the user + connected
account, sets the `recall_token` cookie, and 302-redirects to `APP_ORIGIN`
(`?connected=1` when used by the connect flow). Errors (state mismatch, account
conflict) redirect with an error query param.

### `POST /auth/logout`

Clears the session cookie.

### `GET /auth/me`

```json
{ "id": "uuid", "email": "…", "name": "…" }
```

---

## Accounts

Base `GET /accounts/…`, all auth-protected.

### `GET /accounts`

Lists connected accounts:

```json
[
  { "id": "uuid", "provider_key": "gmail", "provider_display_name": "Gmail",
    "account_identifier": "me@example.com", "display_label": "me@example.com",
    "is_active": true, "connected_at": "2026-09-15T…Z" }
]
```

### `GET /accounts/providers`

```json
[ { "key": "gmail", "display_name": "Gmail", "auth_type": "oauth", "is_active": true } ]
```

### `POST /accounts/connect`

Body: `{ "provider": "gmail" }`. Gates on the provider being active, then
returns `{ "redirect_url": "https://accounts.google.com…" }` for the browser to
follow in a popup.

### `POST /accounts/{id}/sync`

Ownership-checked, then returns immediately ("Sync started") while Gmail sync
runs in the background under its own DB session.

### `PATCH /accounts/{id}/toggle`

Flips `is_active`, returns the updated `AccountSummary`.

---

## Conversations

### `GET /conversations`

```json
[ { "id": "uuid", "title": "New chat", "started_at": "…", "last_modified_at": "…" } ]
```

### `POST /conversations`

Optional body `{ "title": "…" }`. Creates a conversation (or reuses the
draft/active one via `get_or_create`). Returns a `Conversation`.

### `GET /conversations/{id}`

Full message history, oldest first. Each message:

```json
{
  "id": "uuid", "conversation_id": "uuid",
  "direction": "user", "content": "…", "status": "sent",
  "sources": null, "attachments": [], "created_at": "…", "edited_at": null
}
```

`attachments` lists the images/files sent with a question:
`{ "id", "filename", "mime_type", "size_bytes", "is_image", "url" }`, where
`url` is `/api/chat/uploads/{id}`.

### `PATCH /conversations/{id}/messages/{messageId}`

Quota gated. Edits one of your questions: `{ "content": "new text" }`. Every
message after it is deleted and Recall answers it again. Returns the same
`data` as `POST /chat` (`edited_at` is set on the question).

### `DELETE /conversations/{id}/messages/{messageId}`

Deletes a message. Deleting a question also deletes the answer right after it.
`data`: `{ "deleted_ids": ["uuid", …] }`.

### `DELETE /conversations/{id}`

Deletes the conversation and all its messages (CASCADE).

---

## Chat

### `POST /chat`

Auth **and** daily-quota gated (`plan.max_daily_queries`, `-1` = unlimited).

Request:

```json
{ "conversation_id": "uuid | null", "message": "find the signed contract",
  "account_ids": ["uuid", "…"], "attachment_ids": ["uuid", "…"] }
```

`account_ids` (optional) scopes the search to specific connected accounts.
`attachment_ids` (optional, up to 5) are files uploaded first with
`POST /chat/uploads`; `message` may be empty when files are attached.

Response `data`:

```json
{
  "conversation": { "id": "uuid", "title": "…", "started_at": "…", "last_modified_at": "…" },
  "question": { "…": "the stored question, same shape as message" },
  "message": {
    "id": "uuid", "conversation_id": "uuid", "direction": "assistant",
    "content": "…grounded answer…", "status": "sent",
    "sources": [
      { "type": "email", "ref_id": "uuid", "account_label": "…", "subject": "…",
        "sender": "…", "snippet": "…", "url": "https://mail.google.com/…" }
    ],
    "created_at": "…"
  }
}
```

Behavior details:

- **Greetings/small talk** return a canned reply, no `sources`, and are **not**
  charged against the quota.
- **No qualified hits** (below `SEARCH_MIN_SIMILARITY`, default 0.30): "I
  couldn't find anything about that in your connected accounts." — no invented
  sources.
- **All models quota-limited:** "I've reached my daily AI limit — please try
  again tomorrow."
- Quota is incremented only when a real, sourced answer is produced and stored.
- **Attachments:** images and PDFs go to Gemini as files; Word/text files as
  their text. Recall answers from the files even when no email matches.

### `POST /chat/uploads`

Multipart field `file`. Images (png, jpg, webp, gif, heic), PDF, .docx, .txt,
.md, .csv, .json; up to 10 MB. Returns an attachment (see above). Send its id
in `attachment_ids`.

### `GET /chat/uploads/{id}`

The file's bytes, for its owner only. Images and PDFs are served inline,
anything else as a download.

### `POST /chat/transcribe`

Voice input. Multipart field `audio` (webm, ogg, mp4, mpeg, wav), up to 10 MB.
Returns `{ "text": "…" }`; the web app puts it in the message box, nothing is
sent. Uses Gemini; limited to 60 recordings per user per hour.

---

## Users

### `GET /users/me`

```json
{
  "id": "uuid", "name": "…", "primary_email": "…", "profile_picture_url": "…",
  "plan": { "id": "uuid", "name": "free", "max_daily_queries": 20, "memory_limit_gb": 0.5 },
  "plan_usage": 3, "last_plan_reset": "…", "created_at": "…"
}
```

### `GET /users/me/stats`

```json
{
  "emails_indexed": 128, "attachments": 5, "links": 23, "conversations": 4,
  "messages_sent": 41, "quota_used": 3, "quota_limit": 20, "storage_used": 42
}
```

Live `COUNT(*)` values rendered at request time.

### `DELETE /users/me`

Body: `{ "confirm": "DELETE" }` (anything else is rejected). Wipes the user and
all tenant data (accounts → emails/attachments/links, conversations).

---

## Support

### `POST /support`

Rate limited (5/hour per IP, in-memory). Body:

```json
{ "name": "…", "email": "…", "category": "…", "message": "…" }
```

Delivers to `SUPPORT_RECIPIENT` via Gmail SMTP. No session required.