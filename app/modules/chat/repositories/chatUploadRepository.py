import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, undefer

from app.modules.chat.models.chatUpload import ChatUpload


class ChatUploadRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, upload: ChatUpload) -> ChatUpload:
        self.session.add(upload)
        self.session.flush()
        return upload

    def findOwned(self, uploadId: uuid.UUID, userId: uuid.UUID, withData: bool = False) -> ChatUpload | None:
        query = select(ChatUpload).where(ChatUpload.id == uploadId, ChatUpload.user_id == userId)
        if withData:
            query = query.options(undefer(ChatUpload.data))
        return self.session.scalars(query).first()

    def listUnattached(self, uploadIds: list[uuid.UUID], userId: uuid.UUID) -> list[ChatUpload]:
        query = select(ChatUpload).where(
            ChatUpload.id.in_(uploadIds), ChatUpload.user_id == userId, ChatUpload.message_id.is_(None)
        )
        return list(self.session.scalars(query))

    def listWithData(self, messageId: uuid.UUID) -> list[ChatUpload]:
        query = (
            select(ChatUpload)
            .where(ChatUpload.message_id == messageId)
            .options(undefer(ChatUpload.data))
            .order_by(ChatUpload.created_at.asc())
        )
        return list(self.session.scalars(query))
