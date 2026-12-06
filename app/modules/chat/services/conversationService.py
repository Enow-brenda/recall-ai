import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import InvalidRequestError, NotFoundError
from app.modules.chat.dto.sourceDto import SourceDto
from app.modules.chat.models.chatUpload import ChatUpload
from app.modules.chat.models.conversation import DEFAULT_CONVERSATION_TITLE, Conversation
from app.modules.chat.models.message import Message, MessageDirection, MessageStatus
from app.modules.chat.repositories.conversationRepository import ConversationRepository
from app.modules.chat.repositories.messageRepository import MessageRepository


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

    def addUserMessage(self, conversation: Conversation, content: str, uploads: list[ChatUpload] | None = None) -> Message:
        # The first question names the conversation.
        if conversation.hasDefaultTitle():
            if content.strip():
                conversation.title = content.strip()
            elif uploads:
                conversation.title = uploads[0].filename
        return self._addMessage(conversation, MessageDirection.USER, content, [], uploads or [])

    def requireMessage(self, conversation: Conversation, messageId: uuid.UUID) -> Message:
        message = self.messages.findInConversation(messageId, conversation.id)
        if message is None:
            raise NotFoundError("Message not found")
        return message

    def editUserMessage(self, conversation: Conversation, message: Message, content: str) -> Message:
        """New text for a question. Everything after it is dropped so it can be answered again."""
        if message.direction != MessageDirection.USER:
            raise InvalidRequestError("Only your own messages can be edited")
        if not content.strip() and not message.uploads:
            raise InvalidRequestError("The message is empty")
        for later in self.messages.listAfter(message):
            self.messages.delete(later)
        now = datetime.now(timezone.utc)
        if conversation.title == message.content.strip() and content.strip():
            conversation.title = content.strip()
        message.content = content
        message.edited_at = now
        message.status = MessageStatus.SENT
        conversation.last_modified_at = now
        self.session.commit()
        return message

    def deleteMessage(self, message: Message) -> list[uuid.UUID]:
        """Deletes a message. A question takes its answer with it."""
        doomed = [message]
        if message.direction == MessageDirection.USER:
            following = self.messages.listAfter(message)
            if following and following[0].direction == MessageDirection.ASSISTANT:
                doomed.append(following[0])
        deletedIds = [item.id for item in doomed]
        for item in doomed:
            self.messages.delete(item)
        self.session.commit()
        return deletedIds

    def addAssistantMessage(
        self, conversation: Conversation, content: str, sources: list[SourceDto], syncOfferMonths: int | None = None
    ) -> Message:
        return self._addMessage(conversation, MessageDirection.ASSISTANT, content, sources, [], syncOfferMonths)

    def _addMessage(
        self,
        conversation: Conversation,
        direction: MessageDirection,
        content: str,
        sources: list[SourceDto],
        uploads: list[ChatUpload],
        syncOfferMonths: int | None = None,
    ) -> Message:
        now = datetime.now(timezone.utc)
        conversation.last_modified_at = now
        message = Message(
            conversation_id=conversation.id,
            direction=direction,
            content=content,
            status=MessageStatus.SENT,
            sync_offer_months=syncOfferMonths,
            created_at=now,
        )
        message.setSources(sources)
        self.messages.add(message)
        for upload in uploads:
            upload.message_id = message.id
        self.session.commit()
        if uploads:
            self.session.refresh(message, ["uploads"])
        return message
