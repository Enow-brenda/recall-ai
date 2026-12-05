"""Points the Telegram bot at this server and sets its command menu.

Run once after setting TELEGRAM_BOT_TOKEN, TELEGRAM_BOT_USERNAME,
TELEGRAM_WEBHOOK_SECRET and PUBLIC_URL (HTTPS) in .env:
    uv run python scripts/setTelegramWebhook.py
Safe to re-run. deploy/deploy.sh runs it with --if-configured, which does
nothing when no bot is set up.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import API_PREFIX, settings  # noqa: E402
from app.modules.telegram.services.telegramBotService import BOT_COMMANDS  # noqa: E402
from app.modules.telegram.services.telegramClient import TelegramClient  # noqa: E402

WEBHOOK_PATH = f"{API_PREFIX}/telegram/webhook"


def main() -> None:
    if not settings.telegramEnabled():
        if "--if-configured" in sys.argv:
            print("Telegram is not configured; skipping the webhook")
            return
        sys.exit("Set TELEGRAM_BOT_TOKEN, TELEGRAM_BOT_USERNAME and TELEGRAM_WEBHOOK_SECRET in .env first.")
    if not settings.public_url.startswith("https://"):
        sys.exit("Telegram only calls HTTPS webhooks: PUBLIC_URL must start with https://")
    url = settings.public_url.rstrip("/") + WEBHOOK_PATH
    client = TelegramClient()
    client.setWebhook(url, settings.telegram_webhook_secret)
    client.setCommands(BOT_COMMANDS)
    print(f"Telegram webhook set to {url}")


if __name__ == "__main__":
    main()
