import logging
import smtplib
import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import BadGatewayError, NotFoundError, ServiceUnavailableError
from app.core.mailSender import MailSender, SmtpNotConfiguredError
from app.modules.testers.dto.testerRequestDto import JoinTestTeamDto, TesterRequestDto
from app.modules.testers.models.testerRequest import TesterRequest, TesterRequestStatus
from app.modules.testers.repositories.testerRequestRepository import TesterRequestRepository

logger = logging.getLogger(__name__)

ACCEPTED_SUBJECT = "You're on the Recall test team"
ACCEPTED_BODY = (
    "Hi {name},\n\n"
    "Good news: you're in! You can now sign in to Recall with your Google account ({email}):\n"
    "{url}\n\n"
    "{note}"
    "Recall is still in testing, so your feedback means a lot. Reply to this email any time.\n\n"
    "The Recall team\n"
)


class TesterRequestService:
    """Join requests for the test team: sent from the landing page, decided in the admin panel."""

    def __init__(self, session: Session, sender: MailSender | None = None):
        self.session = session
        self.requests = TesterRequestRepository(session)
        self.sender = sender or MailSender()

    def join(self, request: JoinTestTeamDto) -> None:
        """Asking twice keeps one request (the latest name and motivation, if still pending)."""
        existing = self.requests.findByEmail(request.email)
        if existing is None:
            self.requests.add(TesterRequest(name=request.name, email=request.email, motivation=request.motivation))
        elif existing.status == TesterRequestStatus.PENDING:
            existing.name = request.name
            existing.motivation = request.motivation or existing.motivation
        self.session.commit()

    def listAll(self) -> list[TesterRequestDto]:
        return [TesterRequestDto.fromModel(request) for request in self.requests.listAll()]

    def accept(self, requestId: uuid.UUID, note: str | None) -> TesterRequestDto:
        """Marks the request accepted, then emails the person. A failed email can be sent again."""
        request = self._require(requestId)
        if request.status != TesterRequestStatus.ACCEPTED:
            request.status = TesterRequestStatus.ACCEPTED
            request.decided_at = self._now()
            self.session.commit()
        self._sendAcceptance(request, note)
        request.notified_at = self._now()
        self.session.commit()
        return TesterRequestDto.fromModel(request)

    def decline(self, requestId: uuid.UUID) -> TesterRequestDto:
        request = self._require(requestId)
        request.status = TesterRequestStatus.DECLINED
        request.decided_at = self._now()
        self.session.commit()
        return TesterRequestDto.fromModel(request)

    def _sendAcceptance(self, request: TesterRequest, note: str | None) -> None:
        body = ACCEPTED_BODY.format(
            name=request.name,
            email=request.email,
            url=settings.public_url.rstrip("/"),
            note=f"{note.strip()}\n\n" if note and note.strip() else "",
        )
        try:
            self.sender.send(request.email, ACCEPTED_SUBJECT, body, replyTo=settings.support_recipient or None)
        except SmtpNotConfiguredError as error:
            logger.error("Tester acceptance email misconfigured: %s", error)
            raise ServiceUnavailableError("Accepted, but email is not configured on the server, so no email was sent.") from error
        except (smtplib.SMTPException, OSError) as error:
            logger.exception("Sending the tester acceptance email failed")
            raise BadGatewayError("Accepted, but the email could not be sent. Try Send email again.") from error

    def _require(self, requestId: uuid.UUID) -> TesterRequest:
        request = self.requests.findById(requestId)
        if request is None:
            raise NotFoundError("Join request not found")
        return request

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)
