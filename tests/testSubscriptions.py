from datetime import datetime, timedelta, timezone

import pytest

from app.core.database import database
from app.modules.mail.models.email import Email
from app.modules.mail.services.oneClickUnsubscriber import OneClickUnsubscriber
from app.modules.mail.services.subscriptionService import UnsubscribeTargets
from tests.support import createGmailAccount, createUser

NOW = datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)
ONE_CLICK_URL = "https://news.example.com/unsub?u=1"


@pytest.fixture
def oneClickCalls(monkeypatch):
    """Records one-click POSTs; set `result["ok"]` to make the sender refuse."""
    result = {"ok": True, "urls": []}

    def unsubscribe(self, url):
        result["urls"].append(url)
        return result["ok"]

    monkeypatch.setattr(OneClickUnsubscriber, "unsubscribe", unsubscribe)
    return result


def inbox():
    user = createUser()
    with database.sessionScope() as session:
        accountId = createGmailAccount(session, user.id, user.email).id
    return user, accountId


def addEmail(user, accountId, externalId, sender, header, oneClick=False, daysAgo=0, authenticated=True, subject=None):
    with database.sessionScope() as session:
        session.add(
            Email(
                user_id=user.id,
                account_id=accountId,
                external_id=externalId,
                sender=sender,
                subject=subject or f"Issue {externalId}",
                raw_body="news",
                list_unsubscribe=header,
                list_unsubscribe_one_click=oneClick,
                sender_authenticated=authenticated,
                sent_at=NOW - timedelta(days=daysAgo),
            )
        )


def seed():
    user, accountId = inbox()
    addEmail(user, accountId, "n1", "News <News@Example.com>", f"<mailto:u@example.com>, <{ONE_CLICK_URL}>", oneClick=True, subject="Latest")
    addEmail(user, accountId, "n2", "news@example.com", f"<{ONE_CLICK_URL}>", oneClick=True, daysAgo=3)
    addEmail(user, accountId, "s1", "Shop <deals@shop.co>", "<https://shop.co/leave>")
    addEmail(user, accountId, "c1", "club@club.org", "<mailto:leave@club.org?subject=unsubscribe>")
    addEmail(user, accountId, "p1", "Friend <friend@mail.co>", None)  # not a mailing list
    return user, accountId


def listSubscriptions(client, user):
    return client.get("/api/subscriptions", headers=user.headers).json()["data"]


def unsubscribe(client, user, accountId, address):
    return client.post(
        "/api/subscriptions/unsubscribe", json={"account_id": str(accountId), "sender_address": address}, headers=user.headers
    )


def testSendersAreGroupedWithTheirUnsubscribeOption(client):
    user, accountId = seed()
    subscriptions = listSubscriptions(client, user)
    assert [(item["sender_address"], item["email_count"], item["option"]) for item in subscriptions] == [
        ("news@example.com", 2, "one_click"),
        ("club@club.org", 1, "mailto"),
        ("deals@shop.co", 1, "link"),
    ]
    news = subscriptions[0]
    assert news["sender_name"] == "News" and news["last_subject"] == "Latest"
    assert news["account_label"] == user.email and news["unsubscribed_at"] is None


def testOneClickUnsubscribesWithoutLeavingRecall(client, oneClickCalls):
    user, accountId = seed()
    response = unsubscribe(client, user, accountId, "News@example.com")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["outcome"] == "unsubscribed" and data["url"] is None
    assert data["subscription"]["unsubscribed_at"] is not None
    assert oneClickCalls["urls"] == [ONE_CLICK_URL]
    # Unsubscribed senders move to the end of the list.
    assert listSubscriptions(client, user)[-1]["sender_address"] == "news@example.com"


def testFailedOneClickFallsBackToTheSendersPage(client, oneClickCalls):
    user, accountId = seed()
    oneClickCalls["ok"] = False
    data = unsubscribe(client, user, accountId, "news@example.com").json()["data"]
    assert data == {**data, "outcome": "open_link", "url": ONE_CLICK_URL}


def testLinksAndMailtoAreHandedToTheUser(client, oneClickCalls):
    user, accountId = seed()
    data = unsubscribe(client, user, accountId, "deals@shop.co").json()["data"]
    assert (data["outcome"], data["url"]) == ("open_link", "https://shop.co/leave")
    data = unsubscribe(client, user, accountId, "club@club.org").json()["data"]
    assert (data["outcome"], data["url"]) == ("open_mailto", "mailto:leave@club.org?subject=unsubscribe")
    assert oneClickCalls["urls"] == []


def testOneClickNeedsAnAuthenticatedSender(client, oneClickCalls):
    user, accountId = inbox()
    addEmail(user, accountId, "f1", "spoof@bank.co", "<https://bank.co/u>", oneClick=True, authenticated=False)
    assert listSubscriptions(client, user)[0]["option"] == "link"
    assert unsubscribe(client, user, accountId, "spoof@bank.co").json()["data"]["outcome"] == "open_link"
    assert oneClickCalls["urls"] == []


def testOnlyYourOwnInboxes(client, oneClickCalls):
    owner, accountId = seed()
    stranger = createUser("stranger@example.com")
    assert listSubscriptions(client, stranger) == []
    assert unsubscribe(client, stranger, accountId, "news@example.com").status_code == 404
    assert unsubscribe(client, owner, accountId, "friend@mail.co").status_code == 404
    assert oneClickCalls["urls"] == []


def testHeaderParsing():
    targets = UnsubscribeTargets.parse("<mailto:a@b.co>,\r\n <https://x.co/u?a=1\r\n &b=2>, <https://y.co>")
    assert targets.mailto == "mailto:a@b.co"
    assert targets.webUrl == "https://x.co/u?a=1&b=2"
    assert UnsubscribeTargets.parse(None) == UnsubscribeTargets()


@pytest.mark.parametrize(
    "url",
    [
        "http://news.example.com/u",  # not HTTPS
        "https://127.0.0.1/u",
        "https://localhost/u",
        "https://10.0.0.8/u",
        "https://169.254.169.254/latest",
        "https://[::1]/u",
        "https://user:pass@example.com/u",
        "javascript:alert(1)",
    ],
)
def testOneClickRefusesPrivateOrUnsafeUrls(url):
    assert OneClickUnsubscriber.isSafeUrl(url) is False
    assert OneClickUnsubscriber().unsubscribe(url) is False
