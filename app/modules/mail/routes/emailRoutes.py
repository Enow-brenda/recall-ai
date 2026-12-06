import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import getSession
from app.modules.auth.dependencies import getCurrentUser
from app.modules.mail.controllers.emailController import EmailController
from app.modules.users.models.user import User

emailsRouter = APIRouter(prefix="/emails", tags=["Mail"])


@emailsRouter.get("/{sourceId}")
def getEmail(sourceId: uuid.UUID, user: User = Depends(getCurrentUser), session: Session = Depends(getSession)):
    """The whole email behind a chat source (an email id, or one of its attachments' ids)."""
    return EmailController(session).get(user, sourceId)
