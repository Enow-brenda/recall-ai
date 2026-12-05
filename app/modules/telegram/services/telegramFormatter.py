import re

from app.modules.chat.dto.sourceDto import SourceDto
from app.modules.telegram.services.telegramClient import TelegramClient

MAX_ANSWER_CHARS = 3000  # leaves room for the sources under the answer
MAX_SOURCE_LABEL_CHARS = 80
BOLD_PATTERN = re.compile(r"\*\*(.+?)\*\*", re.DOTALL)
CODE_PATTERN = re.compile(r"`([^`\n]+)`")
BULLET_PATTERN = re.compile(r"^\s*[-*]\s+", re.MULTILINE)
HEADING_PATTERN = re.compile(r"^#{1,6}\s+(.+)$", re.MULTILINE)
ELLIPSIS = "…"


class TelegramFormatter:
    """Turns Recall's Markdown answers into Telegram's small HTML subset."""

    @classmethod
    def answer(cls, text: str, sources: list[SourceDto]) -> str:
        body = text.strip()
        if len(body) > MAX_ANSWER_CHARS:
            body = body[: MAX_ANSWER_CHARS - 1].rstrip() + ELLIPSIS
        formatted = cls.markdown(body)
        lines = [cls.sourceLine(index, source) for index, source in enumerate(sources, start=1)]
        if lines:
            formatted += "\n\n<b>Sources</b>\n" + "\n".join(lines)
        return formatted

    @staticmethod
    def markdown(text: str) -> str:
        escaped = TelegramClient.escape(text)
        escaped = HEADING_PATTERN.sub(r"<b>\1</b>", escaped)
        escaped = BOLD_PATTERN.sub(r"<b>\1</b>", escaped)
        escaped = CODE_PATTERN.sub(r"<code>\1</code>", escaped)
        return BULLET_PATTERN.sub("• ", escaped)

    @classmethod
    def sourceLine(cls, number: int, source: SourceDto) -> str:
        label = cls.shorten(source.subject or source.sender or "Email", MAX_SOURCE_LABEL_CHARS)
        text = TelegramClient.escape(label)
        if source.url:
            text = f'<a href="{TelegramClient.escape(source.url).replace(chr(34), "&quot;")}">{text}</a>'
        sender = f" · {TelegramClient.escape(cls.shorten(source.sender, MAX_SOURCE_LABEL_CHARS))}" if source.sender else ""
        return f"[{number}] {text}{sender}"

    @staticmethod
    def shorten(text: str | None, maxChars: int) -> str:
        text = " ".join((text or "").split())
        return text if len(text) <= maxChars else text[: maxChars - 1] + ELLIPSIS
