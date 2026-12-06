from dataclasses import dataclass, field
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.modules.accounts.repositories.connectedAccountRepository import ConnectedAccountRepository
from app.modules.chat.dto.sourceDto import SourceDto, SourceType
from app.modules.mail.services.emailViewService import gmailMessageUrl
from app.modules.telegram.repositories.telegramLinkRepository import TelegramLinkRepository
from app.modules.telegram.services.dailyDigestService import (
    MAX_IMPORTANT_LISTED,
    NO_MAIL_TEXT,
    DailyDigest,
    DailyDigestService,
)
from app.modules.users.models.user import User

COMMAND_PREFIX = "/"
SNIPPET_CHARS = 300
SUMMARY_BULLET = "• "
SWITCH_WORDS = {"on": True, "off": False}

HELP_REPLY = (
    "Commands you can type here:\n\n"
    "- `/digest`: a summary of the last 24 hours of mail\n"
    "- `/digest on` · `/digest off`: get that summary on Telegram every morning\n"
    "- `/alerts on` · `/alerts off`: important-mail alerts on Telegram\n"
    "- `/help`: this list\n\n"
    "Anything else is a question about your inbox."
)
NEEDS_TELEGRAM_REPLY = "This one is delivered on Telegram. Connect Telegram in **Settings → Telegram** first."
DIGEST_ON_REPLY = "The daily digest is **on**. It arrives on Telegram at {hour}:00 ({zone}); change the time in Settings."
DIGEST_OFF_REPLY = "The daily digest is **off**."
ALERTS_ON_REPLY = "Important-mail alerts are **on**."
ALERTS_OFF_REPLY = "Important-mail alerts are **off**."


@dataclass
class CommandReply:
    content: str
    sources: list[SourceDto] = field(default_factory=list)


class ChatCommandService:
    """The bot's slash commands, typed in the web chat. They are free: no search, no quota."""

    def __init__(self, session: Session):
        self.session = session
        self.links = TelegramLinkRepository(session)

    @staticmethod
    def isCommand(text: str) -> bool:
        text = (text or "").strip()
        return text.startswith(COMMAND_PREFIX) and len(text) > 1 and not text[1].isspace()

    def run(self, user: User, text: str) -> CommandReply:
        parts = text.strip().split(maxsplit=1)
        command = parts[0][1:].lower()
        argument = parts[1].strip().lower() if len(parts) > 1 else ""
        if command == "digest" and argument not in SWITCH_WORDS:
            return self.digest(user)
        if command in ("digest", "alerts") and argument in SWITCH_WORDS:
            return self.switch(user, command, SWITCH_WORDS[argument])
        return CommandReply(HELP_REPLY)

    def digest(self, user: User) -> CommandReply:
        link = self.links.findForUser(user.id)
        digest = DailyDigestService(self.session).collect(user.id, link, datetime.now(timezone.utc))
        return CommandReply(self.formatMarkdown(digest), self.sources(user, digest))

    def switch(self, user: User, command: str, enabled: bool) -> CommandReply:
        link = self.links.findForUser(user.id)
        if link is None or not link.isLinked():
            return CommandReply(NEEDS_TELEGRAM_REPLY)
        if command == "digest":
            link.digest_enabled = enabled
            reply = DIGEST_ON_REPLY.format(hour=f"{link.digest_hour:02d}", zone=link.time_zone) if enabled else DIGEST_OFF_REPLY
        else:
            link.alerts_enabled = enabled
            reply = ALERTS_ON_REPLY if enabled else ALERTS_OFF_REPLY
        self.session.commit()
        return CommandReply(reply)

    @classmethod
    def formatMarkdown(cls, digest: DailyDigest) -> str:
        lines = [f"**Your daily digest** · {digest.day}", ""]
        if not digest.total:
            return "\n".join([*lines, NO_MAIL_TEXT])
        lines.append(f"**{DailyDigestService.plural(digest.total, 'new email')}** in the last 24 hours")
        if digest.accounts:
            lines += ["", *(f"- {label}: {count}" for label, count in digest.accounts)]
        if digest.summary:
            points = [line.strip().removeprefix(SUMMARY_BULLET).strip() for line in digest.summary.splitlines()]
            lines += ["", "**What needs you**", "", *(f"- {point}" for point in points if point)]
        if digest.important:
            lines += ["", f"**Important ({len(digest.important)})**", ""]
            for number, email in enumerate(digest.important[:MAX_IMPORTANT_LISTED], start=1):
                lines.append(f"- {email.subject or '(no subject)'} [{number}]")
            extra = len(digest.important) - MAX_IMPORTANT_LISTED
            if extra > 0:
                lines.append(f"- …and {extra} more")
        if digest.bulk:
            lines += ["", "📰 " + " · ".join(digest.bulk)]
        return "\n".join(lines)

    def sources(self, user: User, digest: DailyDigest) -> list[SourceDto]:
        """The listed important emails, as cards that open in the side panel."""
        accounts = {account.id: account for account in ConnectedAccountRepository(self.session).listForUser(user.id)}
        sources = []
        for email in digest.important[:MAX_IMPORTANT_LISTED]:
            account = accounts.get(email.account_id)
            sources.append(
                SourceDto(
                    type=SourceType.EMAIL,
                    ref_id=email.id,
                    account_label=account.display_label if account else None,
                    subject=email.subject,
                    sender=email.sender,
                    snippet=(email.raw_body or "")[:SNIPPET_CHARS],
                    url=gmailMessageUrl(account.provider.key if account else None, email),
                )
            )
        return sources
