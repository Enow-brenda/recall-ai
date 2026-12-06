import uuid

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import ServiceUnavailableError
from app.modules.push.dto.pushDto import PushStatusDto, PushSubscribeDto
from app.modules.push.models.pushSubscription import PushSubscription
from app.modules.push.repositories.pushSubscriptionRepository import PushSubscriptionRepository

USER_AGENT_CHARS = 255


class PushService:
    """Which of a user's devices receive push notifications."""

    def __init__(self, session: Session):
        self.session = session
        self.subscriptions = PushSubscriptionRepository(session)

    def status(self, userId: uuid.UUID) -> PushStatusDto:
        if not settings.webPushEnabled():
            return PushStatusDto(available=False)
        return PushStatusDto(available=True, public_key=settings.vapid_public_key, devices=self.subscriptions.countForUser(userId))

    def subscribe(self, userId: uuid.UUID, request: PushSubscribeDto, userAgent: str | None) -> PushStatusDto:
        if not settings.webPushEnabled():
            raise ServiceUnavailableError("Push notifications are not set up on this server")
        # One endpoint is one device: re-subscribing moves it to whoever is signed in now.
        subscription = self.subscriptions.findByEndpoint(request.endpoint) or self.subscriptions.add(
            PushSubscription(endpoint=request.endpoint)
        )
        subscription.user_id = userId
        subscription.p256dh = request.keys.p256dh
        subscription.auth = request.keys.auth
        subscription.user_agent = (userAgent or "")[:USER_AGENT_CHARS] or None
        self.session.commit()
        return self.status(userId)

    def unsubscribe(self, userId: uuid.UUID, endpoint: str) -> PushStatusDto:
        subscription = self.subscriptions.findByEndpoint(endpoint)
        if subscription is not None and subscription.user_id == userId:
            self.subscriptions.delete(subscription)
            self.session.commit()
        return self.status(userId)
