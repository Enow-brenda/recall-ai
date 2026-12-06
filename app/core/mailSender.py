import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.core.config import settings

SMTP_TIMEOUT_SECONDS = 15  # a dead SMTP server must not hang the request


class SmtpNotConfiguredError(Exception):
    """SMTP settings are missing on the server."""


class MailSender:
    """Sends plain-text email from Recall's own address over SMTP (SSL)."""

    def send(self, to: str, subject: str, body: str, replyTo: str | None = None) -> None:
        """Raises SmtpNotConfiguredError, smtplib.SMTPException or OSError on failure."""
        self.ensureConfigured()
        message = MIMEMultipart()
        message["From"] = settings.smtp_username
        message["To"] = to
        message["Subject"] = subject
        if replyTo:
            message["Reply-To"] = replyTo
        message.attach(MIMEText(body, "plain", "utf-8"))
        with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=SMTP_TIMEOUT_SECONDS) as server:
            server.login(settings.smtp_username, settings.smtp_password)
            server.sendmail(settings.smtp_username, to, message.as_string())

    @staticmethod
    def ensureConfigured(extra: tuple[tuple[str, str], ...] = ()) -> None:
        required = (("SMTP_USERNAME", settings.smtp_username), ("SMTP_PASSWORD", settings.smtp_password), *extra)
        missing = [name for name, value in required if not value]
        if missing:
            raise SmtpNotConfiguredError("Missing server setting(s): " + ", ".join(missing))
