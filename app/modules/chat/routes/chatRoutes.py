from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import getSession
from app.modules.auth.dependencies import requireQuota
from app.modules.chat.controllers.chatController import ChatController
from app.modules.chat.dto.chatMessageDto import ChatRequestDto
from app.modules.users.models.user import User

chatRouter = APIRouter(tags=["Chat"])


@chatRouter.post("/chat")
def ask(request: ChatRequestDto, user: User = Depends(requireQuota), session: Session = Depends(getSession)):
    return ChatController(session).ask(user, request)

