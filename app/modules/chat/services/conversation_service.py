import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.modules.chat.dto.source_dto import SourceDto
from app.modules.chat.models.conversation import DEFAULT_CONVERSATION_TITLE, Conversation
from app.modules.chat.models.message import Message, MessageDirection, MessageStatus
from app.modules.chat.repositories.conversation_repository import ConversationRepository
from app.modules.chat.repositories.message_repository import MessageRepository


class ConversationService:
    def __init__(self, session: Session):
        self.session = session
        self.conversations = ConversationRepository(session)
        self.messages = MessageRepository(session)

    def requireOwned(self, conversationId: uuid.UUID, userId: uuid.UUID) -> Conversation:
        conversation = self.conversations.findOwned(conversationId, userId)
        if conversation is None:
            raise NotFoundError("Conversation not found")
        return conversation

    def listForUser(self, userId: uuid.UUID) -> list[Conversation]:
        return self.conversations.listForUser(userId)

    def create(self, userId: uuid.UUID, title: str | None = None) -> Conversation:
        now = datetime.now(timezone.utc)
        conversation = Conversation(
            user_id=userId,
            title=title or DEFAULT_CONVERSATION_TITLE,
            started_at=now,
            last_modified_at=now,
        )
        self.conversations.add(conversation)
        self.session.commit()
        return conversation

    def getOrCreate(self, userId: uuid.UUID, conversationId: uuid.UUID | None) -> Conversation:
        if conversationId is not None:
            return self.requireOwned(conversationId, userId)
        return self.create(userId)

    def delete(self, conversation: Conversation) -> None:
        self.conversations.delete(conversation)
        self.session.commit()

    def listMessages(self, conversation: Conversation) -> list[Message]:
        return self.messages.listForConversation(conversation.id)

    def recentMessages(self, conversation: Conversation, limit: int) -> list[Message]:
        return self.messages.latestForConversation(conversation.id, limit)

    def addUserMessage(self, conversation: Conversation, content: str) -> Message:
        # The first question names the conversation.
        if conversation.hasDefaultTitle() and content.strip():
            conversation.title = content.strip()
        return self._addMessage(conversation, MessageDirection.USER, content, [])

    def addAssistantMessage(self, conversation: Conversation, content: str, sources: list[SourceDto]) -> Message:
        return self._addMessage(conversation, MessageDirection.ASSISTANT, content, sources)

    def _addMessage(
        self, conversation: Conversation, direction: MessageDirection, content: str, sources: list[SourceDto]
    ) -> Message:
        now = datetime.now(timezone.utc)
        conversation.last_modified_at = now
        message = Message(
            conversation_id=conversation.id,
            direction=direction,
            content=content,
            status=MessageStatus.SENT,
            created_at=now,
        )
        message.setSources(sources)
        self.messages.add(message)
        self.session.commit()
        return message
