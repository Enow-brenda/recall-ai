import base64
import logging
import re
import uuid
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse

from app.modules.mail.models.attachment import Attachment
from app.modules.mail.models.email import Email
from app.modules.mail.models.link import Link
from app.modules.mail.services.attachmentTextExtractor import MAX_EXTRACT_CHARS, AttachmentTextExtractor

logger = logging.getLogger(__name__)

URL_PATTERN = re.compile(r'https?://[^\s<>"\']+')
LINK_CONTEXT_CHARS = 80
LINK_SNIPPET_MAX_CHARS = 200
GMAIL_USER = "me"
ONE_CLICK_UNSUBSCRIBE_VALUE = "list-unsubscribe=one-click"  # RFC 8058
AUTH_PASS_MARKERS = ("dkim=pass", "spf=pass")
LIST_ID_MAX_CHARS = 255


class GmailMessageParser:
    """Builds an Email (with its Attachments and Links) from a Gmail API message.

    Embeddings are not computed here: the sync embeds a whole batch of parsed
    emails in one go (see EmailEmbedder).
    """

    def __init__(self):
        self.extractor = AttachmentTextExtractor()

    def parse(self, userId: uuid.UUID, accountId: uuid.UUID, messageId: str, raw: dict, gmailApi) -> Email:
        payload = raw["payload"]
        headers = {header["name"].lower(): header["value"] for header in payload.get("headers", [])}
        body = self._extractBody(payload)
        parts = self._flattenParts(payload)
        subject = headers.get("subject")

        email = Email(
            user_id=userId,
            account_id=accountId,
            external_id=messageId,
            thread_id=raw.get("threadId"),
            sender=headers.get("from"),
            subject=subject,
            raw_body=body,
            has_attachment=any(part.get("filename") for part in parts),
            has_link=bool(URL_PATTERN.search(body)),
            sent_at=self._parseDate(headers.get("date")),
            list_unsubscribe=headers.get("list-unsubscribe"),
            list_unsubscribe_one_click=self._isOneClickUnsubscribe(headers.get("list-unsubscribe-post")),
            list_id=self._truncate(headers.get("list-id"), LIST_ID_MAX_CHARS),
            sender_authenticated=self._senderAuthenticated(headers.get("authentication-results")),
            label_ids=raw.get("labelIds"),
        )
        email.attachments = [self._buildAttachment(messageId, part, gmailApi) for part in parts if part.get("filename")]
        email.links = self._buildLinks(body)
        return email

    def _buildAttachment(self, messageId: str, part: dict, gmailApi) -> Attachment:
        bodyInfo = part.get("body", {}) or {}
        attachment = Attachment(
            filename=part["filename"],
            mime_type=part.get("mimeType"),
            size_bytes=bodyInfo.get("size"),
            gmail_attachment_id=bodyInfo.get("attachmentId"),
        )
        text = self._downloadText(gmailApi, messageId, attachment)
        if text:
            attachment.extracted_text = text[:MAX_EXTRACT_CHARS]
        return attachment

    def _downloadText(self, gmailApi, messageId: str, attachment: Attachment) -> str | None:
        if gmailApi is None or not attachment.gmail_attachment_id:
            return None
        try:
            response = (
                gmailApi.users()
                .messages()
                .attachments()
                .get(userId=GMAIL_USER, messageId=messageId, id=attachment.gmail_attachment_id)
                .execute()
            )
            return self.extractor.extract(attachment.filename, base64.urlsafe_b64decode(response["data"]))
        except Exception:
            logger.exception("Attachment download failed for message %s", messageId)
            return None

    def _buildLinks(self, body: str) -> list[Link]:
        seen: set[str] = set()
        links: list[Link] = []
        for match in URL_PATTERN.finditer(body):
            url = match.group()
            if url in seen:
                continue
            seen.add(url)
            try:
                domain = urlparse(url).netloc
            except ValueError:
                continue  # malformed, e.g. "https://[broken": skip the link, keep the email
            start = max(0, match.start() - LINK_CONTEXT_CHARS)
            end = min(len(body), match.end() + LINK_CONTEXT_CHARS)
            snippet = " ".join(body[start:end].split())[:LINK_SNIPPET_MAX_CHARS]
            links.append(Link(url=url, domain=domain, context_snippet=snippet))
        return links

    def _extractBody(self, payload: dict) -> str:
        # Gmail nests MIME parts; take the first part that has body data.
        data = payload.get("body", {}).get("data")
        if data:
            return base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
        for part in payload.get("parts", []):
            text = self._extractBody(part)
            if text:
                return text
        return ""

    def _flattenParts(self, payload: dict) -> list[dict]:
        if "parts" not in payload:
            return [payload]
        parts: list[dict] = []
        for part in payload["parts"]:
            parts.extend(self._flattenParts(part))
        return parts

    @staticmethod
    def _truncate(value: str | None, maxChars: int) -> str | None:
        return value[:maxChars] if value else None

    @staticmethod
    def _isOneClickUnsubscribe(listUnsubscribePost: str | None) -> bool:
        return bool(listUnsubscribePost) and ONE_CLICK_UNSUBSCRIBE_VALUE in listUnsubscribePost.lower()

    @staticmethod
    def _senderAuthenticated(authenticationResults: str | None) -> bool | None:
        """DKIM or SPF passed per the receiving server; None when the header is absent."""
        if not authenticationResults:
            return None
        results = authenticationResults.lower()
        return any(marker in results for marker in AUTH_PASS_MARKERS)

    @staticmethod
    def _parseDate(raw: str | None) -> datetime:
        if not raw:
            return datetime.now(timezone.utc)
        try:
            return parsedate_to_datetime(raw)
        except (TypeError, ValueError):
            return datetime.now(timezone.utc)
