import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import getSession
from app.modules.auth.dependencies import getCurrentUser
from app.modules.chat.controllers.conversation_controller import ConversationController
from app.modules.chat.dto.conversation_dto import CreateConversationDto
from app.modules.users.models.user import User

conversationsRouter = APIRouter(prefix="/conversations", tags=["Conversations"])


@conversationsRouter.get("")
def listConversations(user: User = Depends(getCurrentUser), session: Session = Depends(getSession)):
    return ConversationController(session).listConversations(user)


@conversationsRouter.post("")
def createConversation(
    request: CreateConversationDto | None = None,
    user: User = Depends(getCurrentUser),
    session: Session = Depends(getSession),
):
    return ConversationController(session).createConversation(user, request)


@conversationsRouter.get("/{conversationId}")
def listMessages(conversationId: uuid.UUID, user: User = Depends(getCurrentUser), session: Session = Depends(getSession)):
    return ConversationController(session).listMessages(user, conversationId)


@conversationsRouter.delete("/{conversationId}")
def deleteConversation(
    conversationId: uuid.UUID, user: User = Depends(getCurrentUser), session: Session = Depends(getSession)
):
    return ConversationController(session).deleteConversation(user, conversationId)
