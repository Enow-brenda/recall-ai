from datetime import datetime, timedelta, timezone

import pytest

from app.core.config import settings
from app.core.database import database
from app.core.mailSender import MailSender, SmtpNotConfiguredError
from app.modules.chat.models.llmUsage import LlmPurpose, LlmUsage
from app.modules.chat.services.llmService import LlmService
from tests.support import createGmailAccount, createUser

ADMIN_EMAIL = "boss@recall.test"


@pytest.fixture(autouse=True)
def freshRateLimit(monkeypatch):
    from app.modules.testers.controllers.testerController import joinRateLimiter

    monkeypatch.setattr(joinRateLimiter, "_timestamps", {})


@pytest.fixture
def admin(monkeypatch):
    monkeypatch.setattr(settings, "admin_emails", f" {ADMIN_EMAIL.upper()} , other@recall.test")
    return createUser(ADMIN_EMAIL, "Boss")


@pytest.fixture
def mailbox(monkeypatch):
    sent: list[tuple[str, str, str]] = []
    monkeypatch.setattr(MailSender, "send", lambda self, to, subject, body, replyTo=None: sent.append((to, subject, body)))
    return sent


def join(client, **fields):
    body = {"name": "Ana Ngono", "email": "Ana@Example.com", "motivation": "I get too much mail"}
    body.update(fields)
    return client.post("/api/testers", json=body)


# joining the test team


def testAnyoneCanAskToJoinOnce(client, admin):
    assert join(client).status_code == 200
    assert join(client, name="Ana N.", motivation="").status_code == 200  # same email: one request
    assert join(client, email="not-an-email").status_code == 422
    assert join(client, name="  ").status_code == 422

    requests = client.get("/api/admin/testers", headers=admin.headers).json()["data"]
    assert len(requests) == 1
    assert (requests[0]["name"], requests[0]["email"], requests[0]["status"]) == ("Ana N.", "ana@example.com", "pending")
    assert requests[0]["motivation"] == "I get too much mail"  # an empty one does not erase it


def testAcceptingEmailsThePersonAndDecliningDoesNot(client, admin, mailbox):
    join(client)
    join(client, name="Bo", email="bo@example.com", motivation=None)
    requests = {item["email"]: item["id"] for item in client.get("/api/admin/testers", headers=admin.headers).json()["data"]}

    accepted = client.post(
        f"/api/admin/testers/{requests['ana@example.com']}/accept", json={"note": "Welcome aboard!"}, headers=admin.headers
    ).json()["data"]
    assert accepted["status"] == "accepted" and accepted["notified_at"] is not None
    to, subject, body = mailbox[-1]
    assert to == "ana@example.com" and "test team" in subject
    assert "Hi Ana Ngono" in body and "Welcome aboard!" in body

    declined = client.post(f"/api/admin/testers/{requests['bo@example.com']}/decline", headers=admin.headers).json()["data"]
    assert declined["status"] == "declined" and len(mailbox) == 1


def testAcceptingWithoutEmailSetUpSaysSo(client, admin, monkeypatch):
    def notConfigured(self, *args, **kwargs):
        raise SmtpNotConfiguredError("Missing SMTP_USERNAME")

    monkeypatch.setattr(MailSender, "send", notConfigured)
    join(client)
    requestId = client.get("/api/admin/testers", headers=admin.headers).json()["data"][0]["id"]
    response = client.post(f"/api/admin/testers/{requestId}/accept", headers=admin.headers)
    assert response.status_code == 503 and "no email was sent" in response.json()["message"]
    request = client.get("/api/admin/testers", headers=admin.headers).json()["data"][0]
    assert request["status"] == "accepted" and request["notified_at"] is None


# admin access and stats


def testOnlyAdminsGetIn(client, admin):
    someone = createUser("someone@example.com")
    assert client.get("/api/admin/stats", headers=someone.headers).status_code == 403
    assert client.get("/api/admin/testers", headers=someone.headers).status_code == 403
    assert client.get("/api/admin/stats").status_code == 401
    assert client.get("/api/users/me", headers=admin.headers).json()["data"]["is_admin"] is True
    assert client.get("/api/users/me", headers=someone.headers).json()["data"]["is_admin"] is False


def testStatsCountUsersQuestionsAndTokens(client, admin, monkeypatch):
    def answer(self, question, sources, attachments=()):
        self.tokensUsed += 120
        return "It's in this email [1]."

    monkeypatch.setattr(LlmService, "answer", answer)
    monkeypatch.setattr(LlmService, "rewriteQuery", lambda self, history, question: question)
    user = createUser("asker@example.com")
    with database.sessionScope() as session:
        accountId = createGmailAccount(session, user.id, user.email).id
    from tests.testTelegram import addEmail

    addEmail(user.id, accountId)
    client.post("/api/chat", json={"message": "where is the invoice?"}, headers=user.headers)
    client.post("/api/chat", json={"message": "hello"}, headers=user.headers)  # small talk: no AI call
    with database.sessionScope() as session:
        yesterday = datetime.now(timezone.utc) - timedelta(days=1)
        session.add(LlmUsage(user_id=user.id, purpose=LlmPurpose.DIGEST, tokens=30, created_at=yesterday))
    join(client)

    for _ in range(4):
        join(client)
    assert join(client).status_code == 429  # five an hour from one address

    stats = client.get("/api/admin/stats", headers=admin.headers).json()["data"]
    assert stats["total_users"] == 2 and stats["new_users_today"] == 2
    assert stats["messages_today"] == 2 and stats["active_users_today"] == 1
    assert stats["tokens_today"] == 120 and stats["tokens_total"] == 150
    assert stats["pending_tester_requests"] == 1
    assert len(stats["days"]) == 14
    assert stats["days"][-1]["messages"] == 2 and stats["days"][-2]["tokens"] == 30
    assert "invoice" not in str(stats)  # counts only, never content
