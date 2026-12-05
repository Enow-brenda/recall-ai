import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import getSession
from app.modules.auth.dependencies import getCurrentUser, requireQuota
from app.modules.chat.controllers.chatController import ChatController
from app.modules.chat.controllers.conversationController import ConversationController
from app.modules.chat.dto.chatMessageDto import EditMessageDto
from app.modules.chat.dto.conversationDto import CreateConversationDto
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


@conversationsRouter.patch("/{conversationId}/messages/{messageId}")
def editMessage(
    conversationId: uuid.UUID,
    messageId: uuid.UUID,
    request: EditMessageDto,
    user: User = Depends(requireQuota),
    session: Session = Depends(getSession),
):
    """New text for one of your questions; Recall answers it again and later turns are dropped."""
    return ChatController(session).editMessage(user, conversationId, messageId, request)


@conversationsRouter.delete("/{conversationId}/messages/{messageId}")
def deleteMessage(
    conversationId: uuid.UUID,
    messageId: uuid.UUID,
    user: User = Depends(getCurrentUser),
    session: Session = Depends(getSession),
):
    """Deletes a message; deleting a question also deletes its answer."""
    return ChatController(session).deleteMessage(user, conversationId, messageId)
