import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.push.models.pushSubscription import PushSubscription


class PushSubscriptionRepository:
    def __init__(self, session: Session):
        self.session = session

    def findByEndpoint(self, endpoint: str) -> PushSubscription | None:
        return self.session.scalars(select(PushSubscription).where(PushSubscription.endpoint == endpoint)).first()

    def listForUser(self, userId: uuid.UUID) -> list[PushSubscription]:
        return list(self.session.scalars(select(PushSubscription).where(PushSubscription.user_id == userId)))

    def countForUser(self, userId: uuid.UUID) -> int:
        return self.session.scalar(select(func.count(PushSubscription.id)).where(PushSubscription.user_id == userId)) or 0

    def add(self, subscription: PushSubscription) -> PushSubscription:
        self.session.add(subscription)
        return subscription

    def delete(self, subscription: PushSubscription) -> None:
        self.session.delete(subscription)
