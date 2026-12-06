from datetime import datetime, timezone

from app.core.config import settings
from app.core.mailSender import MailSender, SmtpNotConfiguredError  # noqa: F401  (re-exported for callers)
from app.modules.support.dto.supportRequestDto import SupportRequestDto

SUBJECT_PREFIX = "[Recall Support]"
ANONYMOUS_SENDER = "Anonymous"
NO_REPLY_ADDRESS = "no-reply"
SEPARATOR_WIDTH = 40


class SupportMailService:
    """Sends contact-form messages to the support inbox over SMTP."""

    def __init__(self, sender: MailSender | None = None):
        self.sender = sender or MailSender()

    def send(self, request: SupportRequestDto) -> None:
        """Raises on failure so the caller reports the real outcome."""
        MailSender.ensureConfigured((("SUPPORT_RECIPIENT", settings.support_recipient),))
        category = request.categoryOrDefault()
        body = (
            f"Category: {category}\n"
            f"From: {request.name or ANONYMOUS_SENDER} <{request.email or NO_REPLY_ADDRESS}>\n"
            f"Time: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}\n"
            f"{'=' * SEPARATOR_WIDTH}\n\n"
            f"{request.message}\n"
        )
        self.sender.send(settings.support_recipient, f"{SUBJECT_PREFIX} {category}", body, replyTo=request.email or None)
