import uuid

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.core.database import getSession
from app.modules.auth.dependencies import getCurrentUser, requireQuota
from app.modules.chat.controllers.chatController import ChatController
from app.modules.chat.dto.chatMessageDto import ChatRequestDto
from app.modules.chat.services.chatUploadService import MAX_AUDIO_BYTES, MAX_UPLOAD_BYTES
from app.modules.users.models.user import User

chatRouter = APIRouter(tags=["Chat"])


@chatRouter.post("/chat")
def ask(request: ChatRequestDto, user: User = Depends(requireQuota), session: Session = Depends(getSession)):
    return ChatController(session).ask(user, request)


@chatRouter.post("/chat/uploads")
def uploadFile(
    file: UploadFile = File(...), user: User = Depends(getCurrentUser), session: Session = Depends(getSession)
):
    """Attach an image or file; send its id in `attachment_ids` with the question."""
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    return ChatController(session).upload(user, file.filename, data)


@chatRouter.get("/chat/uploads/{uploadId}")
def downloadFile(uploadId: uuid.UUID, user: User = Depends(getCurrentUser), session: Session = Depends(getSession)):
    return ChatController(session).download(user, uploadId)


@chatRouter.post("/chat/transcribe")
def transcribe(
    audio: UploadFile = File(...), user: User = Depends(getCurrentUser), session: Session = Depends(getSession)
):
    """Voice input: speech to text. The text goes back into the message box; nothing is sent."""
    data = audio.file.read(MAX_AUDIO_BYTES + 1)
    return ChatController(session).transcribe(user, audio.content_type, data)
