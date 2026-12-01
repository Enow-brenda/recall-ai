from tests.support import createUser


def testProfileShowsPlanAndUsage(client):
    user = createUser("me@example.com", "Me")
    profile = client.get("/api/users/me", headers=user.headers).json()["data"]
    assert (profile["name"], profile["primary_email"], profile["plan"]["max_daily_queries"]) == ("Me", "me@example.com", 25)


def testStatsStartAtZero(client):
    user = createUser()
    stats = client.get("/api/users/me/stats", headers=user.headers).json()["data"]
    assert stats == {
        "emails_indexed": 0, "attachments": 0, "links": 0, "conversations": 0,
        "messages_sent": 0, "quota_used": 0, "quota_limit": 25, "storage_used": 0,
    }


def testAccountDeletionNeedsConfirmation(client):
    user = createUser()
    response = client.request("DELETE", "/api/users/me", headers=user.headers, json={"confirm": "yes"})
    assert response.status_code == 400
    assert client.get("/api/users/me", headers=user.headers).status_code == 200


def testDeletingAccountRemovesTheUser(client):
    user = createUser()
    response = client.request("DELETE", "/api/users/me", headers=user.headers, json={"confirm": "DELETE"})
    assert response.status_code == 200
    assert client.get("/api/users/me", headers=user.headers).status_code == 401
