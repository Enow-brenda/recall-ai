from datetime import date, datetime

from sqlalchemy import Date, cast, func, select
from sqlalchemy.orm import Session

from app.modules.chat.models.conversation import Conversation
from app.modules.chat.models.llmUsage import LlmUsage
from app.modules.chat.models.message import Message, MessageDirection
from app.modules.testers.models.testerRequest import TesterRequest, TesterRequestStatus
from app.modules.users.models.user import User

UTC = "UTC"


def utcDay(column):
    return cast(func.timezone(UTC, column), Date)


class AdminStatsRepository:
    """Counts only: never reads what anyone wrote."""

    def __init__(self, session: Session):
        self.session = session

    def countUsers(self, since: datetime | None = None) -> int:
        query = select(func.count(User.id))
        if since is not None:
            query = query.where(User.created_at >= since)
        return self.session.scalar(query) or 0

    def countActiveUsers(self, since: datetime) -> int:
        query = (
            select(func.count(func.distinct(Conversation.user_id)))
            .join(Message, Message.conversation_id == Conversation.id)
            .where(Message.direction == MessageDirection.USER, Message.created_at >= since)
        )
        return self.session.scalar(query) or 0

    def questionsPerDay(self, since: datetime) -> dict[date, int]:
        day = utcDay(Message.created_at)
        query = (
            select(day, func.count(Message.id))
            .where(Message.direction == MessageDirection.USER, Message.created_at >= since)
            .group_by(day)
        )
        return {row[0]: row[1] for row in self.session.execute(query)}

    def tokensPerDay(self, since: datetime) -> dict[date, int]:
        day = utcDay(LlmUsage.created_at)
        query = select(day, func.sum(LlmUsage.tokens)).where(LlmUsage.created_at >= since).group_by(day)
        return {row[0]: int(row[1] or 0) for row in self.session.execute(query)}

    def totalTokens(self) -> int:
        return int(self.session.scalar(select(func.coalesce(func.sum(LlmUsage.tokens), 0))) or 0)

    def countPendingTesterRequests(self) -> int:
        query = select(func.count(TesterRequest.id)).where(TesterRequest.status == TesterRequestStatus.PENDING)
        return self.session.scalar(query) or 0
