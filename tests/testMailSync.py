import pytest

from app.core.config import settings
from app.core.database import database
from app.core.exceptions import InvalidRequestError
from app.modules.accounts.models.oauthCredentials import OAuthCredentials
from app.modules.accounts.repositories.connectedAccountRepository import ConnectedAccountRepository
from app.modules.auth.dto.googleDto import GoogleTokensDto
from app.modules.auth.services.googleOauthService import GoogleOAuthService
from app.modules.mail.repositories.emailRepository import EmailRepository
from app.modules.mail.services import gmailApiFactory
from app.modules.mail.services.gmailSyncService import GmailSyncService
from app.modules.users.repositories.userRepository import UserRepository
from app.modules.mail.services.embeddingService import EmbeddingService
from tests.support import FAKE_VECTOR, FakeGmailApi, FakeGmailMessage, createGmailAccount, createUser


@pytest.fixture
def gmail(monkeypatch):
    api = FakeGmailApi([FakeGmailMessage("m1", "Invoice m1"), FakeGmailMessage("m2", "Invoice m2", attachmentName=None)])
    monkeypatch.setattr(gmailApiFactory, "build", lambda *args, **kwargs: api)
    monkeypatch.setattr(
        GoogleOAuthService, "refreshAccessToken", lambda self, token: GoogleTokensDto(access_token="fresh", expires_in=3600)
    )
    return api


def syncAccount(accountId) -> int:
    with database.sessionScope() as session:
        account = ConnectedAccountRepository(session).findById(accountId)
        return GmailSyncService(session).syncAccount(account)


def newAccount(email="me@example.com"):
    user = createUser(email)
    with database.sessionScope() as session:
        return user, createGmailAccount(session, user.id, email).id


def testSyncStoresEmailsWithAttachmentsAndLinks(gmail):
    user, accountId = newAccount()
    assert syncAccount(accountId) == 2
    with database.sessionScope() as session:
        users = UserRepository(session)
        assert (users.countEmails(user.id), users.countAttachments(user.id), users.countLinks(user.id)) == (2, 1, 2)


def testSecondSyncSkipsStoredEmails(gmail):
    _, accountId = newAccount()
    syncAccount(accountId)
    assert syncAccount(accountId) == 0


def testStaleTokenIsRefreshedAndSaved(gmail):
    _, accountId = newAccount()
    syncAccount(accountId)
    with database.sessionScope() as session:
        assert ConnectedAccountRepository(session).findById(accountId).getCredentials().access_token == "fresh"


def testMissingRefreshTokenAsksToReconnect(gmail):
    _, accountId = newAccount()
    with database.sessionScope() as session:
        account = ConnectedAccountRepository(session).findById(accountId)
        account.setCredentials(OAuthCredentials.fromTokens("old", 60, None))
    with pytest.raises(InvalidRequestError, match="Reconnect"):
        syncAccount(accountId)


def testBulkMailAndSenderAuthHeadersAreStored(gmail):
    gmail.messageById["m1"].headers = {
        "List-Unsubscribe": "<https://news.shop.co/unsub?u=1>, <mailto:unsub@shop.co>",
        "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
        "List-Id": "Shop News <news.shop.co>",
        "Authentication-Results": "mx.google.com; dkim=pass header.i=@shop.co; spf=pass",
    }
    gmail.messageById["m2"].headers = {"Authentication-Results": "mx.google.com; dkim=fail; spf=softfail"}
    _, accountId = newAccount()
    syncAccount(accountId)
    with database.sessionScope() as session:
        first, second = EmailRepository(session).listForAccount(accountId)
        assert first.list_unsubscribe.startswith("<https://news.shop.co/unsub")
        assert (first.list_unsubscribe_one_click, first.list_id, first.sender_authenticated) == (True, "Shop News <news.shop.co>", True)
        assert (second.list_unsubscribe, second.list_unsubscribe_one_click, second.sender_authenticated) == (None, False, False)


def testSyncFollowsGmailPagesUpToTheLimit(gmail, monkeypatch):
    api = FakeGmailApi([FakeGmailMessage(f"m{index}", f"Note {index}", attachmentName=None) for index in range(250)])
    monkeypatch.setattr(gmailApiFactory, "build", lambda *args, **kwargs: api)
    monkeypatch.setattr(settings, "max_sync_messages", 230)
    user, accountId = newAccount()

    assert syncAccount(accountId) == 230
    assert api.listCalls == 3  # 100 + 100 + 30
    with database.sessionScope() as session:
        assert UserRepository(session).countEmails(user.id) == 230


def testEmbeddingsAreBatchedPerChunk(gmail, monkeypatch):
    calls: list[int] = []

    def embedTexts(self, texts, task):
        calls.append(len(texts))
        return [FAKE_VECTOR for _ in texts]

    monkeypatch.setattr(EmbeddingService, "embedTexts", embedTexts)
    user, accountId = newAccount()
    syncAccount(accountId)

    assert calls == [3]  # two emails and one attachment, in one call
    with database.sessionScope() as session:
        emails = EmailRepository(session).listForAccount(accountId)
        assert all(email.embedding is not None for email in emails)
        assert all(attachment.embedding is not None for email in emails for attachment in email.attachments)


def testFirstSyncOnlyReadsTheLastSixMonths(gmail, monkeypatch):
    api = FakeGmailApi(
        [
            FakeGmailMessage("recent", "Recent", attachmentName=None, ageDays=30),
            FakeGmailMessage("old", "Old", attachmentName=None, ageDays=300),
        ]
    )
    monkeypatch.setattr(gmailApiFactory, "build", lambda *args, **kwargs: api)
    _, accountId = newAccount()

    assert syncAccount(accountId) == 1
    with database.sessionScope() as session:
        assert [email.external_id for email in EmailRepository(session).listForAccount(accountId)] == ["recent"]
        assert ConnectedAccountRepository(session).findById(accountId).synced_since is not None


def testWideningTheWindowFetchesTheOlderMonthsOnly(gmail, monkeypatch):
    api = FakeGmailApi(
        [
            FakeGmailMessage("recent", "Recent", attachmentName=None, ageDays=30),
            FakeGmailMessage("lastYear", "Last year", attachmentName=None, ageDays=300),
            FakeGmailMessage("ancient", "Ancient", attachmentName=None, ageDays=500),
        ]
    )
    monkeypatch.setattr(gmailApiFactory, "build", lambda *args, **kwargs: api)
    _, accountId = newAccount()
    syncAccount(accountId)
    with database.sessionScope() as session:
        ConnectedAccountRepository(session).findById(accountId).sync_months = 12

    assert syncAccount(accountId) == 1
    assert " before:" in api.listQueries[-1]
    with database.sessionScope() as session:
        stored = {email.external_id for email in EmailRepository(session).listForAccount(accountId)}
    assert stored == {"recent", "lastYear"}
    assert syncAccount(accountId) == 0  # nothing left to widen


def testMissingGmailPermissionIsReportedWithoutRetrying(gmail, monkeypatch):
    from googleapiclient.errors import HttpError
    from httplib2 import Response

    def refuse(**kwargs):
        raise HttpError(Response({"status": 403}), b'{"error": {"message": "Request had insufficient authentication scopes."}}')

    monkeypatch.setattr(gmail, "getProfile", refuse)
    _, accountId = newAccount()
    with pytest.raises(InvalidRequestError, match="Read your email"):
        syncAccount(accountId)


def testMalformedLinkDoesNotStopTheSync(gmail):
    gmail.messageById["m1"].body = "Broken https://[oops and fine https://studio.co/ok"
    user, accountId = newAccount()
    assert syncAccount(accountId) == 2
    with database.sessionScope() as session:
        assert UserRepository(session).countLinks(user.id) == 2  # m1's good link and m2's link
