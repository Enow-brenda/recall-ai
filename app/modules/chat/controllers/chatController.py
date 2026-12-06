import uuid

from fastapi import Response
from sqlalchemy.orm import Session

from app.core.dto.apiResponseDto import ApiResponseDto
from app.core.exceptions import ServiceUnavailableError
from app.modules.chat.dto.chatMessageDto import ChatRequestDto, DeletedMessagesDto, EditMessageDto
from app.modules.chat.dto.chatUploadDto import ChatUploadDto, TranscriptionDto
from app.modules.chat.models.llmUsage import LlmPurpose
from app.modules.chat.repositories.llmUsageRepository import LlmUsageRepository
from app.modules.chat.services.chatService import ChatService
from app.modules.chat.services.chatUploadService import ChatUploadService
from app.modules.chat.services.conversationService import ConversationService
from app.modules.chat.services.llmService import LlmQuotaLimitedError, LlmService
from app.modules.support.services.rateLimiter import RateLimiter
from app.modules.users.models.user import User

TRANSCRIPTIONS_PER_HOUR = 60
SECONDS_PER_HOUR = 3600
transcriptionRateLimiter = RateLimiter(TRANSCRIPTIONS_PER_HOUR, SECONDS_PER_HOUR)


class ChatController:
    def __init__(self, session: Session):
        self.session = session
        self.service = ChatService(session)

    def ask(self, user: User, request: ChatRequestDto) -> ApiResponseDto:
        return ApiResponseDto.ok(self.service.handleQuestion(user, request))

    def editMessage(
        self, user: User, conversationId: uuid.UUID, messageId: uuid.UUID, request: EditMessageDto
    ) -> ApiResponseDto:
        return ApiResponseDto.ok(self.service.editQuestion(user, conversationId, messageId, request), "Message edited")

    def deleteMessage(self, user: User, conversationId: uuid.UUID, messageId: uuid.UUID) -> ApiResponseDto:
        conversations = ConversationService(self.session)
        conversation = conversations.requireOwned(conversationId, user.id)
        deletedIds = conversations.deleteMessage(conversations.requireMessage(conversation, messageId))
        return ApiResponseDto.ok(DeletedMessagesDto(deleted_ids=deletedIds), "Message deleted")

    def upload(self, user: User, filename: str | None, data: bytes) -> ApiResponseDto:
        upload = ChatUploadService(self.session).store(user.id, filename, data)
        return ApiResponseDto.ok(ChatUploadDto.fromModel(upload), "File uploaded")

    def download(self, user: User, uploadId: uuid.UUID) -> Response:
        upload = ChatUploadService(self.session).requireOwned(uploadId, user.id)
        disposition = "inline" if ChatUploadService.isInline(upload) else "attachment"
        safeName = upload.filename.replace('"', "").encode("ascii", "replace").decode()
        return Response(
            content=upload.data,
            media_type=upload.mime_type,
            headers={
                "Content-Disposition": f'{disposition}; filename="{safeName}"',
                "X-Content-Type-Options": "nosniff",
                "Content-Security-Policy": "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; sandbox",
                "Cache-Control": "private, max-age=86400",
            },
        )

    def transcribe(self, user: User, contentType: str | None, data: bytes) -> ApiResponseDto:
        mimeType = ChatUploadService.checkAudio(contentType, data)
        transcriptionRateLimiter.check(str(user.id))
        llm = LlmService()
        try:
            text = llm.transcribe(data, mimeType)
        except LlmQuotaLimitedError:
            raise ServiceUnavailableError("Voice input has reached its daily limit. Type your message instead.") from None
        except Exception:
            raise ServiceUnavailableError("Couldn't understand the recording. Please try again.") from None
        LlmUsageRepository(self.session).record(user.id, LlmPurpose.TRANSCRIBE, llm)
        self.session.commit()
        return ApiResponseDto.ok(TranscriptionDto(text=text))
