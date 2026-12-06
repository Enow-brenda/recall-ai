from datetime import date

from pydantic import BaseModel


class DailyActivityDto(BaseModel):
    """One UTC day: how many questions were asked and how many AI tokens were used. No content."""

    day: date
    messages: int
    tokens: int


class AdminStatsDto(BaseModel):
    total_users: int
    new_users_today: int
    active_users_today: int  # asked at least one question today (UTC)
    messages_today: int  # questions asked today, on the web and on Telegram
    tokens_today: int
    tokens_total: int
    pending_tester_requests: int
    days: list[DailyActivityDto]  # oldest first, today last
