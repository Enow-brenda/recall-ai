from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import getSession
from app.modules.auth.dependencies import getCurrentUser
from app.modules.mail.controllers.subscriptionController import SubscriptionController
from app.modules.mail.dto.subscriptionDto import UnsubscribeRequestDto
from app.modules.users.models.user import User

subscriptionsRouter = APIRouter(prefix="/subscriptions", tags=["Subscriptions"])


@subscriptionsRouter.get("")
def listSubscriptions(user: User = Depends(getCurrentUser), session: Session = Depends(getSession)):
    """Senders that mail the user through a mailing list, noisiest first."""
    return SubscriptionController(session).list(user)


@subscriptionsRouter.post("/unsubscribe")
def unsubscribe(
    request: UnsubscribeRequestDto, user: User = Depends(getCurrentUser), session: Session = Depends(getSession)
):
    """One-click unsubscribe when the sender supports it; otherwise the link to finish on their page."""
    return SubscriptionController(session).unsubscribe(user, request)
