import smtplib
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.core.config import settings
from app.modules.support.dto.support_request_dto import SupportRequestDto

SMTP_TIMEOUT_SECONDS = 15  # a dead SMTP server must not hang the request
SUBJECT_PREFIX = "[Recall Support]"
ANONYMOUS_SENDER = "Anonymous"
NO_REPLY_ADDRESS = "no-reply"
SEPARATOR_WIDTH = 40


class SmtpNotConfiguredError(Exception):
    """SMTP settings are missing on the server."""


class SupportMailService:
    """Sends contact-form messages to the support inbox over SMTP."""

    def send(self, request: SupportRequestDto) -> None:
        """Raises on failure so the caller reports the real outcome."""
        self._ensureConfigured()
        category = request.categoryOrDefault()
        body = (
            f"Category: {category}\n"
            f"From: {request.name or ANONYMOUS_SENDER} <{request.email or NO_REPLY_ADDRESS}>\n"
            f"Time: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}\n"
            f"{'=' * SEPARATOR_WIDTH}\n\n"
            f"{request.message}\n"
        )
        message = MIMEMultipart()
        message["From"] = settings.smtp_username
        message["To"] = settings.support_recipient
        message["Subject"] = f"{SUBJECT_PREFIX} {category}"
        if request.email:
            message["Reply-To"] = request.email
        message.attach(MIMEText(body, "plain", "utf-8"))

        with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=SMTP_TIMEOUT_SECONDS) as server:
            server.login(settings.smtp_username, settings.smtp_password)
            server.sendmail(settings.smtp_username, settings.support_recipient, message.as_string())

    @staticmethod
    def _ensureConfigured() -> None:
        missing = [
            name
            for name, value in (
                ("SMTP_USERNAME", settings.smtp_username),
                ("SMTP_PASSWORD", settings.smtp_password),
                ("SUPPORT_RECIPIENT", settings.support_recipient),
            )
            if not value
        ]
        if missing:
            raise SmtpNotConfiguredError("Missing server setting(s): " + ", ".join(missing))
