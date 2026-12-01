import pytest

from app.core.database import database
from app.modules.accounts.repositories.connectedAccountRepository import ConnectedAccountRepository
from app.modules.auth.constants import OAUTH_INTENT_COOKIE, OAUTH_STATE_COOKIE, SESSION_COOKIE
from app.modules.auth.dto.oauthIntentDto import OAuthIntentDto, OAuthMode
from app.modules.auth.services.googleOauthService import GoogleOAuthService
from app.modules.users.repositories.userRepository import UserRepository
from tests.support import createUser, googleTokens, googleUser, pendingSyncIdentifiers

STATE = "state-123"


@pytest.fixture
def fakeGoogle(monkeypatch):
    """Google answers with whatever the test puts in `google`."""
    google = {"tokens": googleTokens(), "user": googleUser("new@example.com")}
    monkeypatch.setattr(GoogleOAuthService, "exchangeCode", lambda self, code: google["tokens"])
    monkeypatch.setattr(GoogleOAuthService, "fetchUserInfo", lambda self, token: google["user"])
    return google


def startOAuth(client, mode: OAuthMode = OAuthMode.LOGIN):
    client.cookies.set(OAUTH_STATE_COOKIE, STATE)
    client.cookies.set(OAUTH_INTENT_COOKIE, OAuthIntentDto(mode=mode).toCookie())


def testLoginRedirectsToGoogleWithStateCookies(client):
    response = client.get("/api/auth/login", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"].startswith("https://accounts.google.com/o/oauth2/v2/auth?")
    assert "redirect_uri=http%3A%2F%2Ftestserver%2Fapi%2Fauth%2Fcallback" in response.headers["location"]
    assert {OAUTH_STATE_COOKIE, OAUTH_INTENT_COOKIE} <= set(response.cookies.keys())


def testCallbackRejectsWrongState(client, fakeGoogle):
    startOAuth(client)
    response = client.get("/api/auth/callback?code=c&state=wrong", follow_redirects=False)
    assert response.status_code == 400
    assert response.json()["message"] == "OAuth state mismatch"


def testFirstLoginCreatesUserOnFreePlanAndSignsIn(client, fakeGoogle):
    startOAuth(client)
    response = client.get(f"/api/auth/callback?code=c&state={STATE}", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/auth/callback"
    token = response.cookies[SESSION_COOKIE]
    profile = client.get("/api/users/me", cookies={SESSION_COOKIE: token}).json()["data"]
    assert profile["primary_email"] == "new@example.com"
    assert profile["plan"]["name"] == "free"
    assert pendingSyncIdentifiers() == ["new@example.com"]


def testSecondLoginKeepsStoredRefreshToken(client, fakeGoogle):
    startOAuth(client)
    client.get(f"/api/auth/callback?code=c&state={STATE}", follow_redirects=False)
    fakeGoogle["tokens"] = googleTokens(refreshToken=None)  # Google omits it after first consent
    startOAuth(client)
    client.get(f"/api/auth/callback?code=c&state={STATE}", follow_redirects=False)

    with database.sessionScope() as session:
        user = UserRepository(session).findByEmail("new@example.com")
        accounts = ConnectedAccountRepository(session).listForUser(user.id)
        assert len(accounts) == 1
        assert accounts[0].getCredentials().refresh_token == "refresh-token"


def testConnectFlowAddsInboxToSignedInUser(client, fakeGoogle):
    owner = createUser("owner@example.com")
    fakeGoogle["user"] = googleUser("second@example.com")
    startOAuth(client, OAuthMode.CONNECT)
    response = client.get(f"/api/auth/callback?code=c&state={STATE}", headers=owner.headers, follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/chat?connected=1"
    assert SESSION_COOKIE not in response.cookies  # keeps the current session
    accounts = client.get("/api/accounts", headers=owner.headers).json()["data"]
    assert [a["account_identifier"] for a in accounts] == ["second@example.com"]
    assert pendingSyncIdentifiers() == ["second@example.com"]


def testConnectFlowRequiresSignIn(client, fakeGoogle):
    startOAuth(client, OAuthMode.CONNECT)
    response = client.get(f"/api/auth/callback?code=c&state={STATE}", follow_redirects=False)
    assert response.status_code == 401


def testInboxOwnedByAnotherUserCannotBeConnected(client, fakeGoogle):
    startOAuth(client)
    client.get(f"/api/auth/callback?code=c&state={STATE}", follow_redirects=False)  # new@example.com owns it
    other = createUser("other@example.com")
    client.cookies.clear()  # act only as `other`
    startOAuth(client, OAuthMode.CONNECT)
    response = client.get(f"/api/auth/callback?code=c&state={STATE}", headers=other.headers, follow_redirects=False)
    assert response.status_code == 409


def testLogoutClearsSessionCookie(client):
    response = client.post("/api/auth/logout")
    assert response.status_code == 200
    assert f'{SESSION_COOKIE}=""' in response.headers["set-cookie"]


def testProtectedEndpointsNeedASession(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/users/me", headers={"Authorization": "Bearer not-a-token"}).status_code == 401
