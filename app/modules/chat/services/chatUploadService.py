"""Images and files attached to chat questions.

The type is decided from the file name against an allow-list (never from what
the browser claims), so a stored file can only ever be served as one of these
safe types. Text is extracted up front for documents the model reads as text.
"""
import uuid
from pathlib import PurePath

from sqlalchemy.orm import Session

from app.core.exceptions import InvalidRequestError, NotFoundError
from app.modules.chat.models.chatUpload import ChatUpload
from app.modules.chat.repositories.chatUploadRepository import ChatUploadRepository
from app.modules.mail.services.attachmentTextExtractor import AttachmentTextExtractor

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_FILENAME_CHARS = 255

# Extension -> served MIME type.
IMAGE_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".heic": "image/heic",
    ".heif": "image/heif",
}
DOCUMENT_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".csv": "text/csv",
    ".json": "application/json",
    ".log": "text/plain",
}
ALLOWED_TYPES = {**IMAGE_TYPES, **DOCUMENT_TYPES}
# Types a browser may show in place; everything else is downloaded.
INLINE_TYPES = {*IMAGE_TYPES.values(), "application/pdf"}

AUDIO_TYPES = {"audio/webm", "audio/ogg", "audio/mp4", "audio/mpeg", "audio/wav", "audio/x-wav", "audio/aac"}
MAX_AUDIO_BYTES = 10 * 1024 * 1024


def allowedExtensions() -> list[str]:
    return sorted(ALLOWED_TYPES)


class ChatUploadService:
    def __init__(self, session: Session):
        self.session = session
        self.uploads = ChatUploadRepository(session)
        self.extractor = AttachmentTextExtractor()

    def store(self, userId: uuid.UUID, filename: str | None, data: bytes) -> ChatUpload:
        name = (PurePath(filename or "").name or "file")[:MAX_FILENAME_CHARS]
        mimeType = ALLOWED_TYPES.get(PurePath(name.lower()).suffix)
        if mimeType is None:
            raise InvalidRequestError(
                "This file type is not supported. Use an image, PDF, Word (.docx) or text file."
            )
        if not data:
            raise InvalidRequestError("The file is empty.")
        if len(data) > MAX_UPLOAD_BYTES:
            raise InvalidRequestError(f"Files can be up to {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")

        extracted = None if mimeType in INLINE_TYPES else self.extractor.extract(name, data)
        upload = ChatUpload(
            user_id=userId,
            filename=name,
            mime_type=mimeType,
            size_bytes=len(data),
            data=data,
            extracted_text=extracted,
        )
        self.uploads.add(upload)
        self.session.commit()
        return upload

    def requireOwned(self, uploadId: uuid.UUID, userId: uuid.UUID) -> ChatUpload:
        upload = self.uploads.findOwned(uploadId, userId, withData=True)
        if upload is None:
            raise NotFoundError("File not found")
        return upload

    def claim(self, userId: uuid.UUID, uploadIds: list[uuid.UUID] | None) -> list[ChatUpload]:
        """The user's not-yet-sent uploads, in the order given."""
        if not uploadIds:
            return []
        found = {upload.id: upload for upload in self.uploads.listUnattached(list(dict.fromkeys(uploadIds)), userId)}
        missing = [uploadId for uploadId in uploadIds if uploadId not in found]
        if missing:
            raise InvalidRequestError("An attached file was not found. Attach it again.")
        return [found[uploadId] for uploadId in dict.fromkeys(uploadIds)]

    def withData(self, messageId: uuid.UUID) -> list[ChatUpload]:
        return self.uploads.listWithData(messageId)

    @staticmethod
    def isInline(upload: ChatUpload) -> bool:
        return upload.mime_type in INLINE_TYPES

    @staticmethod
    def checkAudio(contentType: str | None, data: bytes) -> str:
        mimeType = (contentType or "").split(";")[0].strip().lower()
        if mimeType not in AUDIO_TYPES:
            raise InvalidRequestError("Unsupported audio format.")
        if not data:
            raise InvalidRequestError("The recording is empty.")
        if len(data) > MAX_AUDIO_BYTES:
            raise InvalidRequestError("The recording is too long.")
        return mimeType
