from datetime import datetime, time, timedelta, timezone

from sqlalchemy.orm import Session

from app.modules.admin.dto.adminStatsDto import AdminStatsDto, DailyActivityDto
from app.modules.admin.repositories.adminStatsRepository import AdminStatsRepository

DAYS_SHOWN = 14


class AdminStatsService:
    def __init__(self, session: Session):
        self.stats = AdminStatsRepository(session)

    def overview(self, now: datetime | None = None) -> AdminStatsDto:
        now = now or datetime.now(timezone.utc)
        today = now.astimezone(timezone.utc).date()
        startOfToday = datetime.combine(today, time.min, tzinfo=timezone.utc)
        firstDay = today - timedelta(days=DAYS_SHOWN - 1)
        since = datetime.combine(firstDay, time.min, tzinfo=timezone.utc)

        questions = self.stats.questionsPerDay(since)
        tokens = self.stats.tokensPerDay(since)
        days = [
            DailyActivityDto(day=day, messages=questions.get(day, 0), tokens=tokens.get(day, 0))
            for day in (firstDay + timedelta(days=offset) for offset in range(DAYS_SHOWN))
        ]
        return AdminStatsDto(
            total_users=self.stats.countUsers(),
            new_users_today=self.stats.countUsers(since=startOfToday),
            active_users_today=self.stats.countActiveUsers(startOfToday),
            messages_today=questions.get(today, 0),
            tokens_today=tokens.get(today, 0),
            tokens_total=self.stats.totalTokens(),
            pending_tester_requests=self.stats.countPendingTesterRequests(),
            days=days,
        )
