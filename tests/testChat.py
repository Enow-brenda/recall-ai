import pytest

from app.core.database import database
from app.modules.accounts.repositories.connectedAccountRepository import ConnectedAccountRepository
from app.modules.chat.services.llmService import LlmQuotaLimitedError, LlmService
from app.modules.mail.models.email import Email
from app.modules.users.repositories.userRepository import UserRepository
from tests.support import FAKE_VECTOR, createGmailAccount, createUser


@pytest.fixture
def fakeLlm(monkeypatch):
    """The model's answer; set `reply["text"]` or `reply["error"]` per test."""
    reply = {"text": "Studio sent it [2]. Link in [1].", "error": None}

    def answer(self, question, sources, attachments=()):
        reply["attachments"] = list(attachments)
        if reply["error"]:
            raise reply["error"]
        return reply["text"]

    monkeypatch.setattr(LlmService, "answer", answer)
    monkeypatch.setattr(LlmService, "rewriteQuery", lambda self, history, question: question)
    return reply


def userWithEmails(subjects=("Invoice A", "Invoice B")):
    user = createUser()
    with database.sessionScope() as session:
        account = createGmailAccount(session, user.id, user.email)
        for index, subject in enumerate(subjects):
            session.add(
                Email(
                    user_id=user.id,
                    account_id=account.id,
                    external_id=f"gm-{index}",
                    sender="billing@studio.co",
                    subject=subject,
                    raw_body=f"Body of {subject}",
                    embedding=FAKE_VECTOR,
                    sent_at="2026-11-12T10:00:00+00:00",
                )
            )
    return user


def usage(userId) -> int:
    with database.sessionScope() as session:
        return UserRepository(session).findById(userId).plan_usage


def ask(client, user, message, conversationId=None):
    return client.post("/api/chat", headers=user.headers, json={"message": message, "conversation_id": conversationId})


def testGreetingGetsFixedReplyWithoutChargingQuota(client, fakeLlm):
    user = userWithEmails()
    data = ask(client, user, "hello!").json()["data"]
    assert data["message"]["content"].startswith("Hi!")
    assert data["message"]["sources"] is None
    assert usage(user.id) == 0


def testAnswerCitesSourcesInCitationOrderAndChargesQuota(client, fakeLlm):
    user = userWithEmails()
    data = ask(client, user, "which invoices did studio send?").json()["data"]
    sources = data["message"]["sources"]
    assert len(sources) == 2
    assert sources[0]["url"].startswith("https://mail.google.com/")
    assert data["conversation"]["title"] == "which invoices did studio send?"
    assert usage(user.id) == 1


def testNoMatchingEmailsSaysSoAndIsFree(client, fakeLlm):
    user = createUser()
    data = ask(client, user, "where is my passport?").json()["data"]
    assert "couldn't find" in data["message"]["content"]
    assert usage(user.id) == 0


def testModelQuotaErrorIsExplainedAndFree(client, fakeLlm):
    user = userWithEmails()
    fakeLlm["error"] = LlmQuotaLimitedError("429")
    data = ask(client, user, "which invoices did studio send?").json()["data"]
    assert "daily AI limit" in data["message"]["content"]
    assert usage(user.id) == 0


def testDailyQuotaIsEnforced(client, fakeLlm):
    user = userWithEmails()
    with database.sessionScope() as session:
        stored = UserRepository(session).findById(user.id)
        stored.plan_usage = stored.plan.max_daily_queries
    assert ask(client, user, "which invoices?").status_code == 429


def testConversationsBelongToTheirOwner(client, fakeLlm):
    owner, stranger = createUser("owner@example.com"), createUser("stranger@example.com")
    conversation = client.post("/api/conversations", headers=owner.headers, json={"title": None}).json()["data"]
    ask(client, owner, "hi", conversation["id"])

    assert len(client.get(f"/api/conversations/{conversation['id']}", headers=owner.headers).json()["data"]) == 2
    assert client.get(f"/api/conversations/{conversation['id']}", headers=stranger.headers).status_code == 404
    assert ask(client, stranger, "hi", conversation["id"]).status_code == 404
    assert client.delete(f"/api/conversations/{conversation['id']}", headers=stranger.headers).status_code == 404
    assert client.delete(f"/api/conversations/{conversation['id']}", headers=owner.headers).status_code == 200
    assert client.get("/api/conversations", headers=owner.headers).json()["data"] == []


def testNothingFoundOffersToSearchFurtherBackUpToTwoYears(client, fakeLlm):
    user = createUser()
    with database.sessionScope() as session:
        accountId = createGmailAccount(session, user.id, user.email).id
    first = ask(client, user, "where is my passport?").json()["data"]["message"]
    assert "last 6 months" in first["content"] and "last year" in first["content"]
    assert first["sync_offer_months"] == 12

    with database.sessionScope() as session:
        ConnectedAccountRepository(session).findById(accountId).sync_months = 24
    last = ask(client, user, "where is my passport?").json()["data"]["message"]
    assert "last 2 years" in last["content"]
    assert last["sync_offer_months"] is None
