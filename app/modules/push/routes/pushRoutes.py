from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session

from app.core.database import getSession
from app.modules.auth.dependencies import getCurrentUser
from app.modules.push.controllers.pushController import PushController
from app.modules.push.dto.pushDto import PushSubscribeDto, PushUnsubscribeDto
from app.modules.users.models.user import User

pushRouter = APIRouter(prefix="/push", tags=["Push notifications"])


@pushRouter.get("")
def getStatus(user: User = Depends(getCurrentUser), session: Session = Depends(getSession)):
    """Whether push is set up on the server, its public key, and how many of the user's devices get pushes."""
    return PushController(session).status(user)


@pushRouter.post("/subscriptions")
def subscribe(
    request: PushSubscribeDto,
    userAgent: str | None = Header(default=None, alias="User-Agent"),
    user: User = Depends(getCurrentUser),
    session: Session = Depends(getSession),
):
    return PushController(session).subscribe(user, request, userAgent)


@pushRouter.post("/subscriptions/remove")
def unsubscribe(request: PushUnsubscribeDto, user: User = Depends(getCurrentUser), session: Session = Depends(getSession)):
    return PushController(session).unsubscribe(user, request.endpoint)
