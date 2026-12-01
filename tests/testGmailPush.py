import base64
import json

import httplib2
import pytest
from googleapiclient.errors import HttpError

from app.core.config import settings
from app.core.database import database
from app.modules.accounts.repositories.connectedAccountRepository import ConnectedAccountRepository
from app.modules.auth.dto.googleDto import GoogleTokensDto
from app.modules.auth.services.googleOauthService import GoogleOAuthService
from app.modules.jobs.models.job import JobKind
from app.modules.jobs.repositories.jobRepository import JobRepository
from app.modules.jobs.services.jobRunner import JobRunner
from app.modules.jobs.services.syncScheduler import SyncScheduler
from app.modules.mail.services import gmailApiFactory
from app.modules.mail.services.gmailSyncService import GmailSyncService
from app.modules.users.repositories.userRepository import UserRepository
from tests.support import FakeGmailApi, FakeGmailMessage, createGmailAccount, createUser, pendingSyncIdentifiers

PUSH_TOKEN = "push-secret"
TOPIC = "projects/recall/topics/gmail"


@pytest.fixture
def gmail(monkeypatch):
    api = FakeGmailApi([FakeGmailMessage("m1", "First", attachmentName=None)], historyId="1000")
    monkeypatch.setattr(gmailApiFactory, "build", lambda *args, **kwargs: api)
    monkeypatch.setattr(
        GoogleOAuthService, "refreshAccessToken", lambda self, token: GoogleTokensDto(access_token="fresh", expires_in=3600)
    )
    return api


def newAccount(email="me@example.com", isActive=True):
    user = createUser(email)
    with database.sessionScope() as session:
        return user, createGmailAccount(session, user.id, email, isActive).id


def syncAccount(accountId) -> int:
    with database.sessionScope() as session:
        return GmailSyncService(session).syncAccount(ConnectedAccountRepository(session).findById(accountId))


def findAccount(accountId):
    with database.sessionScope() as session:
        return ConnectedAccountRepository(session).findById(accountId)


def messageAdded(messageId: str, labels: list[str]) -> dict:
    return {"messagesAdded": [{"message": {"id": messageId, "labelIds": labels}}]}


def pushBody(email: str) -> dict:
    data = base64.b64encode(json.dumps({"emailAddress": email, "historyId": 2000}).encode()).decode()
    return {"message": {"data": data, "messageId": "1"}, "subscription": "projects/recall/subscriptions/push"}


# incremental sync


def testLaterSyncsReadOnlyTheHistorySinceTheLastOne(gmail):
    user, accountId = newAccount()
    assert syncAccount(accountId) == 1
    assert findAccount(accountId).history_id == "1000"

    gmail.messageById["m2"] = FakeGmailMessage("m2", "New", attachmentName=None)
    gmail.messageById["s1"] = FakeGmailMessage("s1", "Spam", attachmentName=None)
    gmail.historyRecords = [messageAdded("m2", ["INBOX"]), messageAdded("s1", ["SPAM"])]
    gmail.historyId = "2000"
    listCallsBefore = gmail.listCalls

    assert syncAccount(accountId) == 1
    assert gmail.listCalls == listCallsBefore  # no full listing
    assert findAccount(accountId).history_id == "2000"
    with database.sessionScope() as session:
        assert UserRepository(session).countEmails(user.id) == 2


def testExpiredHistoryFallsBackToAFullSync(gmail, monkeypatch):
    _, accountId = newAccount()
    syncAccount(accountId)
    fullList = gmail.list

    def listOrExpired(**kwargs):
        if "startHistoryId" in kwargs:
            raise HttpError(httplib2.Response({"status": 404}), b"history too old")
        return fullList(**kwargs)

    monkeypatch.setattr(gmail, "list", listOrExpired)
    gmail.messageById["m2"] = FakeGmailMessage("m2", "Missed", attachmentName=None)
    gmail.order.insert(0, "m2")

    assert syncAccount(accountId) == 1


# push endpoint


def testPushQueuesASyncOfThatInbox(client, monkeypatch):
    monkeypatch.setattr(settings, "gmail_push_token", PUSH_TOKEN)
    newAccount("me@example.com")
    newAccount("other@example.com")

    response = client.post(f"/api/mail/gmail/push?token={PUSH_TOKEN}", json=pushBody("me@example.com"))
    assert response.status_code == 200
    assert pendingSyncIdentifiers() == ["me@example.com"]


def testPushWithWrongOrUnsetTokenIsRejected(client, monkeypatch):
    newAccount("me@example.com")
    assert client.post("/api/mail/gmail/push?token=guess", json=pushBody("me@example.com")).status_code == 403
    monkeypatch.setattr(settings, "gmail_push_token", PUSH_TOKEN)
    assert client.post("/api/mail/gmail/push?token=guess", json=pushBody("me@example.com")).status_code == 403
    assert pendingSyncIdentifiers() == []


def testMalformedPushIsAcknowledgedAndIgnored(client, monkeypatch):
    monkeypatch.setattr(settings, "gmail_push_token", PUSH_TOKEN)
    body = {"message": {"data": base64.b64encode(b"not json").decode()}}
    response = client.post(f"/api/mail/gmail/push?token={PUSH_TOKEN}", json=body)
    assert (response.status_code, response.json()["message"]) == (200, "Ignored")


def testPushForAPausedInboxQueuesNothing(client, monkeypatch):
    monkeypatch.setattr(settings, "gmail_push_token", PUSH_TOKEN)
    newAccount("me@example.com", isActive=False)
    client.post(f"/api/mail/gmail/push?token={PUSH_TOKEN}", json=pushBody("me@example.com"))
    assert pendingSyncIdentifiers() == []


# watch renewal


def renewJobs(accountId):
    with database.sessionScope() as session:
        return [job for job in JobRepository(session).listForAccount(accountId) if job.kind == JobKind.RENEW_WATCH]


def testWatchIsStartedAndNotRenewedUntilItNearsExpiry(gmail, monkeypatch):
    monkeypatch.setattr(settings, "gmail_pubsub_topic", TOPIC)
    _, accountId = newAccount()
    scheduler, runner = SyncScheduler(database), JobRunner(database)

    scheduler.enqueueActiveAccounts()
    while runner.runNext():
        pass
    assert gmail.watchRequests == [{"topicName": TOPIC, "labelIds": ["INBOX"], "labelFilterBehavior": "INCLUDE"}]
    assert findAccount(accountId).watch_expires_at.year == 2030

    scheduler.enqueueActiveAccounts()
    assert len(renewJobs(accountId)) == 1  # only the finished first one


def testNoWatchWithoutATopic(gmail):
    _, accountId = newAccount()
    SyncScheduler(database).enqueueActiveAccounts()
    assert renewJobs(accountId) == []
