import html
import logging
import threading
from collections.abc import Iterator
from contextlib import contextmanager

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

API_URL = "https://api.telegram.org/bot{token}/{method}"
TIMEOUT_SECONDS = 15
MAX_MESSAGE_CHARS = 4096  # Telegram's limit for one message
HTTP_FORBIDDEN = 403
ELLIPSIS = "…"
# Telegram shows "typing…" for about 5 seconds; resend it a little sooner.
TYPING_REFRESH_SECONDS = 4.0


class TelegramError(Exception):
    """The Bot API refused a call."""


class TelegramChatBlockedError(TelegramError):
    """The user blocked the bot or deleted the chat: nothing can be sent there any more."""


class TelegramClient:
    """The few Telegram Bot API calls Recall makes. Messages use HTML formatting."""

    def __init__(self, token: str | None = None):
        self.token = token or settings.telegram_bot_token

    def sendMessage(self, chatId: int, text: str, buttons: list[tuple[str, str]] | None = None) -> None:
        """`buttons` are (label, url) pairs shown under the message."""
        payload: dict = {
            "chat_id": chatId,
            "text": self.fitMessage(text),
            "parse_mode": "HTML",
            "link_preview_options": {"is_disabled": True},
        }
        if buttons:
            payload["reply_markup"] = {"inline_keyboard": [[{"text": label, "url": url}] for label, url in buttons]}
        self.call("sendMessage", payload)

    def sendTyping(self, chatId: int) -> None:
        try:
            self.call("sendChatAction", {"chat_id": chatId, "action": "typing"})
        except TelegramError:
            pass  # only a hint; the answer still goes out

    @contextmanager
    def keepTyping(self, chatId: int) -> Iterator[None]:
        """Shows "typing…" in the chat until the block ends, however long the reply takes."""
        done = threading.Event()

        def refresh() -> None:
            while True:
                self.sendTyping(chatId)
                if done.wait(TYPING_REFRESH_SECONDS):
                    return

        thread = threading.Thread(target=refresh, name=f"telegram-typing-{chatId}", daemon=True)
        thread.start()
        try:
            yield
        finally:
            done.set()
            thread.join(timeout=TIMEOUT_SECONDS)

    def setWebhook(self, url: str, secret: str) -> None:
        self.call("setWebhook", {"url": url, "secret_token": secret, "allowed_updates": ["message"]})

    def setCommands(self, commands: list[tuple[str, str]]) -> None:
        self.call("setMyCommands", {"commands": [{"command": name, "description": text} for name, text in commands]})

    def call(self, method: str, payload: dict) -> dict:
        if not self.token:
            raise TelegramError("No Telegram bot token is configured")
        try:
            response = httpx.post(API_URL.format(token=self.token, method=method), json=payload, timeout=TIMEOUT_SECONDS)
            body = response.json()
        except (httpx.HTTPError, ValueError) as error:
            raise TelegramError(f"Telegram {method} failed: {error.__class__.__name__}") from None
        if not body.get("ok"):
            description = body.get("description", "unknown error")
            if response.status_code == HTTP_FORBIDDEN:
                raise TelegramChatBlockedError(description)
            raise TelegramError(f"Telegram {method} failed: {description}")
        return body.get("result") or {}

    @staticmethod
    def fitMessage(text: str) -> str:
        return text if len(text) <= MAX_MESSAGE_CHARS else text[: MAX_MESSAGE_CHARS - 1] + ELLIPSIS

    @staticmethod
    def escape(text: str | None) -> str:
        return html.escape(text or "", quote=False)
