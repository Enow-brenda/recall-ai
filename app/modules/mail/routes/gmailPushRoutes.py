from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import getSession
from app.modules.mail.controllers.gmailPushController import GmailPushController
from app.modules.mail.dto.gmailPushDto import PubSubPushDto

gmailPushRouter = APIRouter(prefix="/mail/gmail", tags=["Mail"])


@gmailPushRouter.post("/push")
def receiveGmailPush(push: PubSubPushDto, token: str = "", session: Session = Depends(getSession)):
    """Called by the Pub/Sub push subscription when a watched inbox changes."""
    return GmailPushController(session).receive(push, token)
