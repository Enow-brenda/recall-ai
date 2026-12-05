import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.chat.models.message import Message


class MessageRepository:
    def __init__(self, session: Session):
        self.session = session

    def listForConversation(self, conversationId: uuid.UUID) -> list[Message]:
        query = select(Message).where(Message.conversation_id == conversationId).order_by(Message.created_at.asc())
        return list(self.session.scalars(query))

    def latestForConversation(self, conversationId: uuid.UUID, limit: int) -> list[Message]:
        """The last `limit` messages, oldest first."""
        query = (
            select(Message)
            .where(Message.conversation_id == conversationId)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        return list(reversed(list(self.session.scalars(query))))

    def add(self, message: Message) -> Message:
        self.session.add(message)
        self.session.flush()
        return message

    def findInConversation(self, messageId: uuid.UUID, conversationId: uuid.UUID) -> Message | None:
        query = select(Message).where(Message.id == messageId, Message.conversation_id == conversationId)
        return self.session.scalars(query).first()

    def listAfter(self, message: Message) -> list[Message]:
        """Messages that come after `message` in its conversation, oldest first."""
        query = (
            select(Message)
            .where(Message.conversation_id == message.conversation_id, Message.created_at > message.created_at)
            .order_by(Message.created_at.asc())
        )
        return list(self.session.scalars(query))

    def delete(self, message: Message) -> None:
        self.session.delete(message)
