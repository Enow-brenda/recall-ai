import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.chat.models.conversation import Conversation


class ConversationRepository:
    def __init__(self, session: Session):
        self.session = session

    def findOwned(self, conversationId: uuid.UUID, userId: uuid.UUID) -> Conversation | None:
        query = select(Conversation).where(Conversation.id == conversationId, Conversation.user_id == userId)
        return self.session.scalars(query).first()

    def listForUser(self, userId: uuid.UUID) -> list[Conversation]:
        query = (
            select(Conversation)
            .where(Conversation.user_id == userId)
            .order_by(Conversation.last_modified_at.desc())
        )
        return list(self.session.scalars(query))

    def add(self, conversation: Conversation) -> Conversation:
        self.session.add(conversation)
        self.session.flush()
        return conversation

    def delete(self, conversation: Conversation) -> None:
        self.session.delete(conversation)
