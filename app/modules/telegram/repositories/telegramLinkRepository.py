import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.telegram.models.telegramLink import TelegramLink


class TelegramLinkRepository:
    def __init__(self, session: Session):
        self.session = session

    def findForUser(self, userId: uuid.UUID) -> TelegramLink | None:
        return self.session.scalars(select(TelegramLink).where(TelegramLink.user_id == userId)).first()

    def findByChat(self, chatId: int) -> TelegramLink | None:
        return self.session.scalars(select(TelegramLink).where(TelegramLink.chat_id == chatId)).first()

    def findByTokenHash(self, tokenHash: str) -> TelegramLink | None:
        return self.session.scalars(select(TelegramLink).where(TelegramLink.link_token_hash == tokenHash)).first()

    def listDigestSubscribers(self) -> list[TelegramLink]:
        """Linked chats with the daily digest switched on."""
        query = select(TelegramLink).where(TelegramLink.chat_id.is_not(None), TelegramLink.digest_enabled.is_(True))
        return list(self.session.scalars(query))

    def add(self, link: TelegramLink) -> TelegramLink:
        self.session.add(link)
        return link

    def delete(self, link: TelegramLink) -> None:
        self.session.delete(link)
