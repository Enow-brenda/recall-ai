from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

API_PREFIX = "/api"
PRODUCTION_ENVIRONMENT = "production"
# The web module (React) lives in app/web; its build is served by FastAPI.
DEFAULT_WEB_DIST = Path(__file__).resolve().parents[1] / "web" / "dist"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Recall API"
    app_version: str = "0.2.0"
    environment: str = "dev"

    # Public address of the app. FastAPI serves both the API and the web app here.
    public_url: str = "http://localhost:8000"

    database_url: str = ""

    gemini_api_key: str = ""

    # OpenRouter — free :free model variants / openrouter/free router (chat only;
    # embeddings stay on Gemini). Key from https://openrouter.ai/keys (no card).
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_model: str = "openrouter/free"
    # auto | gemini | openrouter — first configured provider leads; Gemini
    # (gemini_api_key) is always the final fallback.
    llm_provider: str = "auto"

    # How many of an inbox's newest messages a full sync reads (Gmail pages of 100).
    max_sync_messages: int = 2000

    # Worker: how often every active inbox is re-synced, and how long an idle
    # worker sleeps before looking for jobs again.
    sync_interval_minutes: int = 15

    # Real-time Gmail (optional). Topic: projects/<project>/topics/<name>.
    # The push subscription calls /api/mail/gmail/push?token=<gmail_push_token>.
    gmail_pubsub_topic: str | None = None
    gmail_push_token: str | None = None
    worker_poll_seconds: float = 2.0

    # Semantic-search relevance gate — hits with cosine similarity below this
    # are treated as non-matches (no weak "Sources" chips). Lower = permissive.
    search_min_similarity: float = 0.30

    google_client_id: str = ""
    google_client_secret: str = ""
    # Empty = derived from public_url: {public_url}/api/auth/callback
    oauth_redirect_uri: str = ""

    jwt_secret: str = "change-me-in-env"
    jwt_algorithm: str = "HS256"
    jwt_expire_days: int = 7

    # Session cookie flags. The web app and the API share one origin, so
    # SameSite=Lax works everywhere; Secure is on in production (HTTPS).
    auth_cookie_secure: bool | None = None
    auth_cookie_samesite: str = "lax"

    # Only needed if some other origin must call the API (none by default).
    cors_origins: list[str] = []

    # Built web module served at /. Missing build = API only.
    web_dist: Path = DEFAULT_WEB_DIST

    # SMTP — used by POST /api/support to send contact-form emails
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 465
    smtp_username: str = ""
    smtp_password: str = ""
    support_recipient: str = ""

    # Telegram bot (optional). Token from @BotFather; the username is the bot's
    # @name without the @. Telegram calls /api/telegram/webhook and proves it
    # with the secret (scripts/setTelegramWebhook.py registers both).
    telegram_bot_token: str = ""
    telegram_bot_username: str = ""
    telegram_webhook_secret: str = ""

    # Comma-separated emails of the people who can open the admin panel.
    admin_emails: str = ""

    # Web push (optional). Generate the pair with scripts/generateVapidKeys.py.
    vapid_public_key: str = ""
    vapid_private_key: str = ""
    vapid_subject: str = ""  # mailto:you@example.com, told to push services

    def isProduction(self) -> bool:
        return self.environment == PRODUCTION_ENVIRONMENT

    def oauthRedirectUri(self) -> str:
        return self.oauth_redirect_uri or f"{self.public_url.rstrip('/')}{API_PREFIX}/auth/callback"

    def telegramEnabled(self) -> bool:
        return bool(self.telegram_bot_token and self.telegram_bot_username and self.telegram_webhook_secret)

    def isAdminEmail(self, email: str | None) -> bool:
        admins = {address.strip().lower() for address in self.admin_emails.split(",") if address.strip()}
        return bool(email) and email.strip().lower() in admins

    def webPushEnabled(self) -> bool:
        return bool(self.vapid_public_key and self.vapid_private_key and self.vapid_subject)

    def cookieSecure(self) -> bool:
        return self.auth_cookie_secure if self.auth_cookie_secure is not None else self.isProduction()


@lru_cache
def getSettings() -> Settings:
    return Settings()


settings = getSettings()
