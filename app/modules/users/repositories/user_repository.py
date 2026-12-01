import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.modules.chat.models.conversation import Conversation
from app.modules.chat.models.message import Message, MessageDirection
from app.modules.mail.models.attachment import Attachment
from app.modules.mail.models.email import Email
from app.modules.mail.models.link import Link
from app.modules.users.models.user import User


class UserRepository:
    def __init__(self, session: Session):
        self.session = session

    def findById(self, userId: uuid.UUID) -> User | None:
        query = select(User).options(joinedload(User.plan)).where(User.id == userId)
        return self.session.scalars(query).first()

    def findByEmail(self, email: str) -> User | None:
        return self.session.scalars(select(User).where(User.primary_email == email)).first()

    def add(self, user: User) -> User:
        self.session.add(user)
        self.session.flush()  # assigns user.id
        return user

    def delete(self, user: User) -> None:
        self.session.delete(user)

    # ---- counts for the stats page ----

    def countEmails(self, userId: uuid.UUID) -> int:
        return self._scalar(select(func.count()).select_from(Email).where(Email.user_id == userId))

    def countAttachments(self, userId: uuid.UUID) -> int:
        query = select(func.count()).select_from(Attachment).join(Email).where(Email.user_id == userId)
        return self._scalar(query)

    def countLinks(self, userId: uuid.UUID) -> int:
        query = select(func.count()).select_from(Link).join(Email).where(Email.user_id == userId)
        return self._scalar(query)

    def countConversations(self, userId: uuid.UUID) -> int:
        return self._scalar(select(func.count()).select_from(Conversation).where(Conversation.user_id == userId))

    def countSentMessages(self, userId: uuid.UUID) -> int:
        query = (
            select(func.count())
            .select_from(Message)
            .join(Conversation, Message.conversation_id == Conversation.id)
            .where(Conversation.user_id == userId, Message.direction == MessageDirection.USER)
        )
        return self._scalar(query)

    def storageBytes(self, userId: uuid.UUID) -> int:
        """Approximate bytes of indexed text and files for one user."""
        emailBytes = self._scalar(
            select(
                func.coalesce(func.sum(func.octet_length(Email.raw_body)), 0)
                + func.coalesce(func.sum(func.length(func.coalesce(Email.subject, ""))), 0)
                + func.coalesce(func.sum(func.length(func.coalesce(Email.sender, ""))), 0)
            ).where(Email.user_id == userId)
        )
        attachmentBytes = self._scalar(
            select(
                func.coalesce(func.sum(func.coalesce(Attachment.size_bytes, 0)), 0)
                + func.coalesce(func.sum(func.length(func.coalesce(Attachment.extracted_text, ""))), 0)
            )
            .select_from(Attachment)
            .join(Email)
            .where(Email.user_id == userId)
        )
        linkBytes = self._scalar(
            select(
                func.coalesce(func.sum(func.length(Link.url)), 0)
                + func.coalesce(func.sum(func.length(func.coalesce(Link.context_snippet, ""))), 0)
            )
            .select_from(Link)
            .join(Email)
            .where(Email.user_id == userId)
        )
        return int(emailBytes + attachmentBytes + linkBytes)

    def _scalar(self, query) -> int:
        return int(self.session.scalar(query) or 0)

