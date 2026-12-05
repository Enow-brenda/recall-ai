import uuid

from pydantic import BaseModel

from app.core.config import API_PREFIX
from app.modules.chat.models.chatUpload import ChatUpload

UPLOAD_URL = API_PREFIX + "/chat/uploads/{id}"


class ChatUploadDto(BaseModel):
    """An image or file attached to a question. `url` serves its bytes to the owner."""

    id: uuid.UUID
    filename: str
    mime_type: str
    size_bytes: int
    is_image: bool
    url: str

    @classmethod
    def fromModel(cls, upload: ChatUpload) -> "ChatUploadDto":
        return cls(
            id=upload.id,
            filename=upload.filename,
            mime_type=upload.mime_type,
            size_bytes=upload.size_bytes,
            is_image=upload.isImage(),
            url=UPLOAD_URL.format(id=upload.id),
        )


class TranscriptionDto(BaseModel):
    text: str
