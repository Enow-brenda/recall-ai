import logging
import secrets

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dto.apiResponseDto import ApiResponseDto
from app.core.exceptions import PermissionDeniedError
from app.modules.accounts.models.provider import ProviderKey
from app.modules.accounts.repositories.connectedAccountRepository import ConnectedAccountRepository
from app.modules.accounts.repositories.providerRepository import ProviderRepository
from app.modules.jobs.services.jobQueue import JobQueue
from app.modules.mail.dto.gmailPushDto import PubSubPushDto

logger = logging.getLogger(__name__)


class GmailPushController:
    def __init__(self, session: Session):
        self.session = session
        self.accounts = ConnectedAccountRepository(session)
        self.providers = ProviderRepository(session)

    def receive(self, push: PubSubPushDto, token: str) -> ApiResponseDto:
        if not settings.gmail_push_token or not secrets.compare_digest(token, settings.gmail_push_token):
            raise PermissionDeniedError("Invalid push token")
        notification = push.notification()
        if notification is None:
            # Acknowledge anyway: Pub/Sub would redeliver a bad message forever.
            logger.warning("Ignored a Gmail push that is not a mailbox notification")
            return ApiResponseDto.ok(None, "Ignored")
        gmail = self.providers.findByKey(ProviderKey.GMAIL)
        accounts = self.accounts.listActiveByIdentifier(gmail, notification.emailAddress) if gmail else []
        JobQueue(self.session).enqueueAccountSyncs(accounts)
        return ApiResponseDto.ok(None, "Queued")
