from app.core.database import database
from tests.support import createGmailAccount, createUser, pendingSyncIdentifiers


def addAccount(userId, email, isActive=True):
    with database.sessionScope() as session:
        return createGmailAccount(session, userId, email, isActive).id


def testListsOnlyMyAccounts(client):
    me, other = createUser("me@example.com"), createUser("other@example.com")
    addAccount(me.id, "me@example.com")
    addAccount(other.id, "other@example.com")
    accounts = client.get("/api/accounts", headers=me.headers).json()["data"]
    assert [a["account_identifier"] for a in accounts] == ["me@example.com"]
    assert "credentials" not in accounts[0]


def testProvidersListShowsWhichAreAvailable(client):
    me = createUser()
    providers = {p["key"]: p["is_active"] for p in client.get("/api/accounts/providers", headers=me.headers).json()["data"]}
    assert providers == {"gmail": True, "whatsapp": False, "slack": False, "sms": False}


def testToggleFlipsSearchedState(client):
    me = createUser()
    accountId = addAccount(me.id, "me@example.com")
    first = client.patch(f"/api/accounts/{accountId}/toggle", headers=me.headers).json()["data"]
    second = client.patch(f"/api/accounts/{accountId}/toggle", headers=me.headers).json()["data"]
    assert (first["is_active"], second["is_active"]) == (False, True)


def testCannotTouchSomeoneElsesAccount(client):
    me, other = createUser("me@example.com"), createUser("other@example.com")
    accountId = addAccount(other.id, "other@example.com")
    assert client.patch(f"/api/accounts/{accountId}/toggle", headers=me.headers).status_code == 404
    assert client.post(f"/api/accounts/{accountId}/sync", headers=me.headers).status_code == 404


def testConnectStartsGoogleFlowOnlyForAvailableProviders(client):
    me = createUser()
    ok = client.post("/api/accounts/connect", headers=me.headers, json={"provider": "gmail"})
    assert ok.status_code == 200
    assert ok.json()["data"]["redirect_url"].startswith("https://accounts.google.com/")
    assert "prompt=consent" in ok.json()["data"]["redirect_url"]
    assert client.post("/api/accounts/connect", headers=me.headers, json={"provider": "whatsapp"}).status_code == 403
    assert client.post("/api/accounts/connect", headers=me.headers, json={"provider": "fax"}).status_code == 404


def testManualSyncIsQueuedOnce(client):
    me = createUser()
    accountId = addAccount(me.id, "me@example.com")
    for _ in range(2):
        assert client.post(f"/api/accounts/{accountId}/sync", headers=me.headers).status_code == 200
    assert pendingSyncIdentifiers() == ["me@example.com"]
