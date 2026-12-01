from pydantic import BaseModel


class UsageStatsDto(BaseModel):
    emails_indexed: int
    attachments: int
    links: int
    conversations: int
    messages_sent: int
    quota_used: int
    quota_limit: int
    storage_used: int
