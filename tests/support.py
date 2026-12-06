"""Builders and fakes shared by the tests (no network: Google and Gemini are faked)."""
import base64
import uuid
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.core.database import database
from app.modules.accounts.models.connectedAccount import ConnectedAccount
from app.modules.accounts.models.oauthCredentials import OAuthCredentials
from app.modules.accounts.models.provider import ProviderKey
from app.modules.accounts.repositories.providerRepository import ProviderRepository
from app.modules.auth.dto.googleDto import GoogleTokensDto, GoogleUserInfoDto
from app.modules.auth.services.sessionService import SessionService
from app.modules.mail.models.email import EMBEDDING_DIMENSION
from app.modules.users.models.plan import FREE_PLAN_NAME
from app.modules.users.models.user import User
from app.modules.users.repositories.planRepository import PlanRepository

FAKE_VECTOR = [0.1] * EMBEDDING_DIMENSION


def encode(text: str) -> str:
    return base64.urlsafe_b64encode(text.encode()).decode()


@dataclass
class SignedInUser:
    id: uuid.UUID
    email: str
    headers: dict


def createUser(email: str = "user@example.com", name: str = "Test User") -> SignedInUser:
    with database.sessionScope() as session:
        plan = PlanRepository(session).findByName(FREE_PLAN_NAME)
        user = User(name=name, primary_email=email, plan_id=plan.id)
        session.add(user)
        session.flush()
        userId = user.id
    token = SessionService().createToken(userId)
    return SignedInUser(userId, email, {"Authorization": f"Bearer {token}"})


def createGmailAccount(session: Session, userId: uuid.UUID, email: str, isActive: bool = True) -> ConnectedAccount:
    gmail = ProviderRepository(session).findByKey(ProviderKey.GMAIL)
    account = ConnectedAccount(
        user_id=userId,
        provider_id=gmail.id,
        account_identifier=email,
        display_label=email,
        is_active=isActive,
    )
    account.setCredentials(OAuthCredentials.fromTokens("access-token", 3600, "refresh-token"))
    session.add(account)
    session.flush()
    return account


def googleTokens(refreshToken: str | None = "refresh-token") -> GoogleTokensDto:
    return GoogleTokensDto(access_token="access-token", expires_in=3600, refresh_token=refreshToken)


def googleUser(email: str, name: str = "Signed In") -> GoogleUserInfoDto:
    return GoogleUserInfoDto(email=email, name=name, picture=None)


@dataclass
class FakeGmailMessage:
    id: str
    subject: str
    sender: str = "billing@studio.co"
    body: str = "See https://studio.co/invoice for details"
    attachmentName: str | None = "notes.txt"
    attachmentText: str = "quarterly numbers inside"
    headers: dict = field(default_factory=dict)
    labels: list[str] | None = None
    ageDays: int = 1  # how long ago it arrived, for after:/before: searches


class FakeGmailApi:
    """Stands in for googleapiclient's Gmail resource (users().messages()...)."""

    def __init__(self, messages: list[FakeGmailMessage], history: list[dict] | None = None, historyId: str = "1000"):
        self.messageById = {message.id: message for message in messages}
        self.order = [message.id for message in messages]
        self.historyRecords = history or []
        self.historyId = historyId
        self.watchRequests: list[dict] = []
        self.listCalls = 0
        self.listQueries: list[str] = []

    # resource navigation
    def users(self):
        return self

    def messages(self):
        return self

    def attachments(self):
        return self

    def history(self):
        return self

    # calls
    def list(self, **kwargs):
        if "startHistoryId" in kwargs:
            return _Call({"history": self.historyRecords, "historyId": self.historyId})
        self.listCalls += 1
        query = kwargs.get("q", "")
        self.listQueries.append(query)
        matching = [messageId for messageId in self.order if self._matches(self.messageById[messageId], query)]
        pageSize = kwargs.get("maxResults", 100)
        start = int(kwargs.get("pageToken") or 0)
        page = matching[start : start + pageSize]
        result = {"messages": [{"id": messageId} for messageId in page]}
        if start + pageSize < len(matching):
            result["nextPageToken"] = str(start + pageSize)
        return _Call(result)

    def get(self, **kwargs):
        if "messageId" in kwargs:
            message = self.messageById[kwargs["messageId"]]
            return _Call({"data": encode(message.attachmentText)})
        message = self.messageById[kwargs["id"]]
        headers = [
            {"name": "Subject", "value": message.subject},
            {"name": "From", "value": message.sender},
            {"name": "Date", "value": "Tue, 12 Nov 2026 10:00:00 +0000"},
        ] + [{"name": name, "value": value} for name, value in message.headers.items()]
        parts = [{"mimeType": "text/plain", "body": {"data": encode(message.body)}}]
        if message.attachmentName:
            parts.append({"filename": message.attachmentName, "mimeType": "text/plain", "body": {"attachmentId": "a1", "size": 24}})
        result = {"threadId": "t-" + message.id, "historyId": self.historyId, "payload": {"headers": headers, "parts": parts}}
        if message.labels is not None:
            result["labelIds"] = message.labels
        return _Call(result)

    @staticmethod
    def _matches(message: FakeGmailMessage, query: str) -> bool:
        """Understands the after:/before: (epoch seconds) terms the sync sends."""
        import time

        arrived = time.time() - message.ageDays * 86_400
        for term in query.split():
            name, _, value = term.partition(":")
            if (name == "after" and arrived <= int(value)) or (name == "before" and arrived >= int(value)):
                return False
        return True

    def getProfile(self, **kwargs):
        return _Call({"historyId": self.historyId, "emailAddress": "user@example.com"})

    def watch(self, **kwargs):
        self.watchRequests.append(kwargs.get("body", {}))
        return _Call({"historyId": self.historyId, "expiration": "1893456000000"})


class _Call:
    def __init__(self, value):
        self.value = value

    def execute(self):
        return self.value


def pendingSyncIdentifiers() -> list[str]:
    """Inboxes with a sync waiting in the job queue."""
    from sqlalchemy import select

    from app.core.database import database
    from app.modules.accounts.models.connectedAccount import ConnectedAccount
    from app.modules.jobs.models.job import Job, JobKind, JobStatus

    with database.sessionScope() as session:
        query = (
            select(ConnectedAccount.account_identifier)
            .join(Job, Job.account_id == ConnectedAccount.id)
            .where(Job.kind == JobKind.SYNC_ACCOUNT, Job.status == JobStatus.PENDING)
            .order_by(ConnectedAccount.account_identifier)
        )
        return list(session.scalars(query))
