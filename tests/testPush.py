from datetime import datetime, timezone

import pytest

from app.core.config import settings
from app.core.database import database
from app.modules.accounts.repositories.connectedAccountRepository import ConnectedAccountRepository
from app.modules.mail.models.email import Email
from app.modules.push.repositories.pushSubscriptionRepository import PushSubscriptionRepository
from app.modules.push.services.importantMailPusher import ImportantMailPusher
from app.modules.push.services.webPushClient import PushSubscriptionGoneError, WebPushClient
from tests.support import createGmailAccount, createUser

ENDPOINT = "https://push.example.com/send/abc"
SUBSCRIPTION = {"endpoint": ENDPOINT, "keys": {"p256dh": "BPublicKey", "auth": "authSecret"}}


@pytest.fixture
def push(monkeypatch):
    """Push configured, with every message recorded instead of sent."""
    monkeypatch.setattr(settings, "vapid_public_key", "BVapidPublic")
    monkeypatch.setattr(settings, "vapid_private_key", "vapid-private")
    monkeypatch.setattr(settings, "vapid_subject", "mailto:team@recall.test")
    sent: list[tuple[str, dict]] = []
    monkeypatch.setattr(WebPushClient, "send", lambda self, subscription, payload: sent.append((subscription.endpoint, payload)))
    return sent


def testStatusSaysUnavailableWithoutKeys(client):
    user = createUser()
    assert client.get("/api/push", headers=user.headers).json()["data"] == {"available": False, "public_key": None, "devices": 0}
    assert client.post("/api/push/subscriptions", json=SUBSCRIPTION, headers=user.headers).status_code == 503


def testDevicesSubscribeOnceAndUnsubscribe(client, push):
    user = createUser()
    status = client.post("/api/push/subscriptions", json=SUBSCRIPTION, headers=user.headers).json()["data"]
    assert status == {"available": True, "public_key": "BVapidPublic", "devices": 1}
    client.post("/api/push/subscriptions", json=SUBSCRIPTION, headers=user.headers)
    assert client.get("/api/push", headers=user.headers).json()["data"]["devices"] == 1

    insecure = {**SUBSCRIPTION, "endpoint": "http://push.example.com/x"}
    assert client.post("/api/push/subscriptions", json=insecure, headers=user.headers).status_code == 422

    other = createUser("other@example.com")
    client.post("/api/push/subscriptions/remove", json={"endpoint": ENDPOINT}, headers=other.headers)
    assert client.get("/api/push", headers=user.headers).json()["data"]["devices"] == 1  # not theirs
    client.post("/api/push/subscriptions/remove", json={"endpoint": ENDPOINT}, headers=user.headers)
    assert client.get("/api/push", headers=user.headers).json()["data"]["devices"] == 0


def arrived(subject, labels, externalId) -> Email:
    return Email(
        external_id=externalId,
        sender="Boss <boss@work.co>",
        subject=subject,
        raw_body="body",
        label_ids=labels,
        sent_at=datetime.now(timezone.utc),
    )


def testImportantMailIsPushedToEveryDeviceAndGoneDevicesAreDropped(client, push, monkeypatch):
    user = createUser()
    client.post("/api/push/subscriptions", json=SUBSCRIPTION, headers=user.headers)
    second = {**SUBSCRIPTION, "endpoint": "https://push.example.com/send/gone"}
    client.post("/api/push/subscriptions", json=second, headers=user.headers)
    with database.sessionScope() as session:
        accountId = createGmailAccount(session, user.id, "me@work.co").id

    original = WebPushClient.send

    def send(self, subscription, payload):
        if subscription.endpoint.endswith("gone"):
            raise PushSubscriptionGoneError(subscription.endpoint)
        original(self, subscription, payload)

    monkeypatch.setattr(WebPushClient, "send", send)
    emails = [arrived("Contract to sign", ["INBOX", "IMPORTANT"], "m1"), arrived("Sale!", ["INBOX", "CATEGORY_PROMOTIONS"], "m2")]
    with database.sessionScope() as session:
        account = ConnectedAccountRepository(session).findById(accountId)
        assert ImportantMailPusher(session).notify(account, emails) == 1

    assert [(endpoint, payload["title"], payload["body"]) for endpoint, payload in push] == [(ENDPOINT, "Boss", "Contract to sign")]
    with database.sessionScope() as session:
        assert [device.endpoint for device in PushSubscriptionRepository(session).listForUser(user.id)] == [ENDPOINT]
