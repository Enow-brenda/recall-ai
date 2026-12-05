import re
import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.modules.accounts.models.provider import ProviderKey
from app.modules.accounts.repositories.connectedAccountRepository import ConnectedAccountRepository
from app.modules.mail.dto.emailDto import BodyFormat, EmailAttachmentDto, EmailDetailDto, EmailLinkDto
from app.modules.mail.models.email import Email
from app.modules.mail.repositories.emailRepository import EmailRepository

GMAIL_MESSAGE_URL = "https://mail.google.com/mail/u/0/#all/{external_id}"
HTML_PATTERN = re.compile(r"<\s*(html|body|div|p|br|table|span|a)\b", re.IGNORECASE)


def gmailMessageUrl(providerKey: str | None, email: Email) -> str | None:
    """The message in Gmail's own web app, when the email came from Gmail."""
    if providerKey == ProviderKey.GMAIL.value and email.external_id:
        return GMAIL_MESSAGE_URL.format(external_id=email.external_id)
    return None


class EmailViewService:
    """Reads one stored email for the chat's side panel."""

    def __init__(self, session: Session):
        self.emails = EmailRepository(session)
        self.accounts = ConnectedAccountRepository(session)

    def getForSource(self, userId: uuid.UUID, sourceId: uuid.UUID) -> EmailDetailDto:
        """`sourceId` is a chat source's ref_id: an email id, or an attachment id for attachment sources."""
        email = self.emails.findOwned(sourceId, userId)
        focusAttachmentId = None
        if email is None:
            email = self.emails.findOwnedByAttachment(sourceId, userId)
            focusAttachmentId = sourceId if email else None
        if email is None:
            raise NotFoundError("Email not found")

        account = self.accounts.findOwned(email.account_id, userId)
        body = email.raw_body or ""
        return EmailDetailDto(
            id=email.id,
            account_label=account.display_label if account else None,
            subject=email.subject,
            sender=email.sender,
            sent_at=email.sent_at,
            body=body,
            body_format=BodyFormat.HTML if HTML_PATTERN.search(body) else BodyFormat.TEXT,
            url=gmailMessageUrl(account.provider.key if account else None, email),
            attachments=[
                EmailAttachmentDto(id=item.id, filename=item.filename, mime_type=item.mime_type, size_bytes=item.size_bytes)
                for item in email.attachments
            ],
            links=[EmailLinkDto(url=link.url, domain=link.domain) for link in email.links],
            focus_attachment_id=focusAttachmentId,
        )
