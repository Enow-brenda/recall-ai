from datetime import datetime, timedelta, timezone
from email.utils import format_datetime

import pytest

from app.core.config import settings
from app.core.database import database
from app.modules.accounts.repositories.connectedAccountRepository import ConnectedAccountRepository
from app.modules.auth.dto.googleDto import GoogleTokensDto
from app.modules.auth.services.googleOauthService import GoogleOAuthService
from app.modules.chat.services.llmService import LlmService
from app.modules.jobs.services.jobQueue import JobQueue
from app.modules.jobs.services.jobRunner import JobRunner
from app.modules.mail.models.email import Email
from app.modules.mail.services import gmailApiFactory
from app.modules.telegram.alertCategories import AlertCategory
from app.modules.telegram.models.telegramLink import TelegramLink
from app.modules.telegram.repositories.telegramLinkRepository import TelegramLinkRepository
from app.modules.telegram.services.importantMailNotifier import ImportantMailNotifier
from app.modules.telegram.services.telegramClient import TelegramChatBlockedError, TelegramClient
from tests.support import FAKE_VECTOR, FakeGmailApi, FakeGmailMessage, createGmailAccount, createUser

SECRET = "webhook-secret"
CHAT_ID = 4242


@pytest.fixture
def telegram(monkeypatch):
    """Telegram configured, with every Bot API call recorded instead of sent."""
    monkeypatch.setattr(settings, "telegram_bot_token", "123:token")
    monkeypatch.setattr(settings, "telegram_bot_username", "RecallTestBot")
    monkeypatch.setattr(settings, "telegram_webhook_secret", SECRET)
    calls: list[tuple[str, dict]] = []

    def call(self, method, payload):
        calls.append((method, payload))
        return {}

    monkeypatch.setattr(TelegramClient, "call", call)
    return calls


@pytest.fixture
def fakeLlm(monkeypatch):
    monkeypatch.setattr(LlmService, "answer", lambda self, question, sources, attachments=(): "It's in **this** email [1].")
    monkeypatch.setattr(LlmService, "rewriteQuery", lambda self, history, question: question)


def sentTexts(calls) -> list[str]:
    return [payload["text"] for method, payload in calls if method == "sendMessage"]


def update(text: str, chatId: int = CHAT_ID, chatType: str = "private") -> dict:
    return {
        "update_id": 1,
        "message": {
            "message_id": 7,
            "chat": {"id": chatId, "type": chatType},
            "from": {"id": chatId, "username": "yve", "first_name": "Yve"},
            "text": text,
        },
    }


def post(client, body: dict, secret: str | None = SECRET):
    headers = {"X-Telegram-Bot-Api-Secret-Token": secret} if secret else {}
    return client.post("/api/telegram/webhook", json=body, headers=headers)


def linkChat(client, user, chatId: int = CHAT_ID) -> None:
    url = client.post("/api/telegram/connect", headers=user.headers).json()["data"]["url"]
    token = url.split("start=", 1)[1]
    assert post(client, update(f"/start {token}", chatId)).status_code == 200


def findLink(userId) -> TelegramLink | None:
    with database.sessionScope() as session:
        return TelegramLinkRepository(session).findForUser(userId)


# linking


def testStatusSaysUnavailableWithoutABot(client):
    user = createUser()
    data = client.get("/api/telegram", headers=user.headers).json()["data"]
    assert data["available"] is False and data["linked"] is False
    assert client.post("/api/telegram/connect", headers=user.headers).status_code == 503


def testOpeningTheDeepLinkLinksTheChat(client, telegram):
    user = createUser()
    connect = client.post("/api/telegram/connect", headers=user.headers).json()["data"]
    assert connect["url"].startswith("https://t.me/RecallTestBot?start=")

    linkChat(client, user)

    status = client.get("/api/telegram", headers=user.headers).json()["data"]
    assert status == {
        "available": True,
        "linked": True,
        "username": "yve",
        "alerts_enabled": True,
        "alert_categories": ["important"],
        "important_senders": [],
        "important_topics": [],
        "digest_enabled": False,
        "digest_hour": 8,
        "time_zone": "UTC",
        "bot_username": "RecallTestBot",
    }
    assert "Recall is connected" in sentTexts(telegram)[-1]
    assert findLink(user.id).link_token_hash is None  # the token works once


def testALinkTokenWorksOnlyOnceAndExpires(client, telegram):
    user = createUser()
    url = client.post("/api/telegram/connect", headers=user.headers).json()["data"]["url"]
    token = url.split("start=", 1)[1]
    post(client, update(f"/start {token}"))
    post(client, update(f"/start {token}", chatId=999))
    assert "expired" in sentTexts(telegram)[-1]
    assert findLink(user.id).chat_id == CHAT_ID

    other = createUser("other@example.com")
    url = client.post("/api/telegram/connect", headers=other.headers).json()["data"]["url"]
    with database.sessionScope() as session:
        TelegramLinkRepository(session).findForUser(other.id).link_token_expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    post(client, update(f"/start {url.split('start=', 1)[1]}", chatId=999))
    assert findLink(other.id).chat_id is None


def testRelinkingAChatMovesItToTheNewUser(client, telegram):
    first, second = createUser("a@example.com"), createUser("b@example.com")
    linkChat(client, first)
    linkChat(client, second)
    assert findLink(first.id) is None
    assert findLink(second.id).chat_id == CHAT_ID


def testWebhookNeedsTheSecret(client, telegram):
    assert post(client, update("/help"), secret=None).status_code == 403
    assert post(client, update("/help"), secret="wrong").status_code == 403
    assert telegram == []


def testUnknownChatsAreToldHowToConnect(client, telegram):
    post(client, update("where is my invoice?"))
    assert "Connect Telegram" in sentTexts(telegram)[-1]


def testGroupChatsAreIgnored(client, telegram):
    post(client, update("hello", chatType="group"))
    assert telegram == []


def testCommandsToggleAlertsAndUnlink(client, telegram):
    user = createUser()
    linkChat(client, user)
    post(client, update("/alerts off"))
    assert findLink(user.id).alerts_enabled is False
    post(client, update("/alerts@RecallTestBot"))  # no argument: toggles
    assert findLink(user.id).alerts_enabled is True
    post(client, update("/stop"))
    assert findLink(user.id) is None
    assert "disconnected" in sentTexts(telegram)[-1]


def testSettingsEndpointsChangeAlertsAndDisconnect(client, telegram):
    user = createUser()
    linkChat(client, user)
    data = client.patch("/api/telegram", json={"alerts_enabled": False}, headers=user.headers).json()["data"]
    assert data["alerts_enabled"] is False and data["linked"] is True
    data = client.delete("/api/telegram", headers=user.headers).json()["data"]
    assert data["linked"] is False
    assert findLink(user.id) is None


# questions


def addEmail(userId, accountId, **fields) -> None:
    values = dict(
        user_id=userId,
        account_id=accountId,
        external_id="gm-1",
        sender="Studio <billing@studio.co>",
        subject="Invoice <March>",
        raw_body="Invoice body",
        embedding=FAKE_VECTOR,
        sent_at=datetime.now(timezone.utc),
    )
    values.update(fields)
    with database.sessionScope() as session:
        session.add(Email(**values))


def testQuestionsAreAnsweredWithSourcesInOneConversation(client, telegram, fakeLlm):
    user = createUser()
    with database.sessionScope() as session:
        accountId = createGmailAccount(session, user.id, user.email).id
    addEmail(user.id, accountId)
    linkChat(client, user)

    post(client, update("where is the invoice?"))
    answer = sentTexts(telegram)[-1]
    assert "It's in <b>this</b> email [1]." in answer
    assert "Invoice &lt;March&gt;" in answer
    assert 'href="https://mail.google.com/mail/u/0/#all/gm-1"' in answer
    assert any(method == "sendChatAction" for method, _ in telegram)

    conversationId = findLink(user.id).conversation_id
    post(client, update("and the amount?"))
    assert findLink(user.id).conversation_id == conversationId
    history = client.get(f"/api/conversations/{conversationId}", headers=user.headers).json()["data"]
    assert len(history) == 4

    post(client, update("/new"))
    assert findLink(user.id).conversation_id is None


def testQuotaIsRespected(client, telegram, fakeLlm):
    user = createUser()
    linkChat(client, user)
    with database.sessionScope() as session:
        from app.modules.users.repositories.userRepository import UserRepository

        dbUser = UserRepository(session).findById(user.id)
        dbUser.plan_usage = dbUser.plan.max_daily_queries
    post(client, update("where is the invoice?"))
    assert "today's questions" in sentTexts(telegram)[-1]


# important-mail alerts


@pytest.fixture
def gmail(monkeypatch):
    api = FakeGmailApi([FakeGmailMessage("m1", "Old", attachmentName=None)], historyId="1000")
    monkeypatch.setattr(gmailApiFactory, "build", lambda *args, **kwargs: api)
    monkeypatch.setattr(
        GoogleOAuthService, "refreshAccessToken", lambda self, token: GoogleTokensDto(access_token="fresh", expires_in=3600)
    )
    return api


def runSync(accountId) -> None:
    with database.sessionScope() as session:
        JobQueue(session).enqueueAccountSync(accountId)
    while JobRunner(database).runNext():
        pass


def arrivingMessage(messageId, subject, labels, **headers) -> FakeGmailMessage:
    return FakeGmailMessage(
        messageId, subject, sender="Boss <boss@work.co>", body="<p>Please sign &amp; return</p>", attachmentName=None,
        headers={"Date": format_datetime(datetime.now(timezone.utc)), **headers}, labels=labels,
    )


def testImportantNewMailIsSentToTelegram(client, telegram, gmail):
    user = createUser()
    with database.sessionScope() as session:
        accountId = createGmailAccount(session, user.id, "me@work.co").id
    linkChat(client, user)
    runSync(accountId)  # the first, full sync reads old mail: no alerts
    assert not [text for text in sentTexts(telegram) if "Important email" in text]

    important = ["INBOX", "IMPORTANT", "UNREAD"]
    gmail.messageById.update(
        {
            "m2": arrivingMessage("m2", "Contract to sign", important),
            "m3": arrivingMessage("m3", "Weekly digest", important, **{"List-Unsubscribe": "<https://news.co/u>"}),
            "m4": arrivingMessage("m4", "Sale!", important + ["CATEGORY_PROMOTIONS"]),
            "m5": arrivingMessage("m5", "Lunch?", ["INBOX", "UNREAD"]),
        }
    )
    gmail.historyRecords = [{"messagesAdded": [{"message": {"id": mid, "labelIds": ["INBOX"]}}]} for mid in ["m2", "m3", "m4", "m5"]]
    gmail.historyId = "2000"
    runSync(accountId)

    alerts = [(method, payload) for method, payload in telegram if "Important email" in payload.get("text", "")]
    assert len(alerts) == 1
    payload = alerts[0][1]
    assert payload["chat_id"] == CHAT_ID
    assert "Contract to sign" in payload["text"] and "Please sign &amp; return" in payload["text"]
    assert payload["reply_markup"]["inline_keyboard"][0][0]["url"].endswith("#all/m2")


def notifierEmail(**fields) -> Email:
    values = dict(
        external_id="x1",
        sender="Boss <boss@work.co>",
        subject="Contract",
        raw_body="Sign it",
        label_ids=["INBOX", "IMPORTANT"],
        sent_at=datetime.now(timezone.utc),
    )
    values.update(fields)
    return Email(**values)


def testWhatCountsAsImportant():
    assert ImportantMailNotifier.isImportant(notifierEmail())
    assert not ImportantMailNotifier.isImportant(notifierEmail(label_ids=["INBOX"]))
    assert not ImportantMailNotifier.isImportant(notifierEmail(label_ids=["IMPORTANT"]))  # archived
    assert not ImportantMailNotifier.isImportant(notifierEmail(label_ids=["INBOX", "IMPORTANT", "CATEGORY_UPDATES"]))
    assert not ImportantMailNotifier.isImportant(notifierEmail(list_id="<news.example.com>"))
    assert not ImportantMailNotifier.isImportant(notifierEmail(sender_authenticated=False))
    assert not ImportantMailNotifier.isImportant(notifierEmail(sent_at=datetime.now(timezone.utc) - timedelta(days=3)))
    assert ImportantMailNotifier.isImportant(notifierEmail(sent_at=datetime.now().replace(tzinfo=None)))


def testAlertsRespectTheSwitchTheCapAndBlockedChats(client, telegram, monkeypatch):
    user = createUser()
    with database.sessionScope() as session:
        accountId = createGmailAccount(session, user.id, "me@work.co").id
    linkChat(client, user)
    emails = [notifierEmail(external_id=f"x{index}") for index in range(7)]

    def notify():
        with database.sessionScope() as session:
            account = ConnectedAccountRepository(session).findById(accountId)
            return ImportantMailNotifier(session).notify(account, emails)

    telegram.clear()
    assert notify() == 5
    assert "2 more important emails" in sentTexts(telegram)[-1]

    client.patch("/api/telegram", json={"alerts_enabled": False}, headers=user.headers)
    telegram.clear()
    assert notify() == 0 and telegram == []

    client.patch("/api/telegram", json={"alerts_enabled": True}, headers=user.headers)

    def blocked(self, method, payload):
        raise TelegramChatBlockedError("Forbidden: bot was blocked by the user")

    monkeypatch.setattr(TelegramClient, "call", blocked)
    assert notify() == 0
    assert findLink(user.id) is None


def testEachCategoryPicksItsKindOfMail():
    def matches(categories, **fields):
        return ImportantMailNotifier.isImportant(notifierEmail(**fields), [AlertCategory(value) for value in categories])

    assert matches(["personal"], label_ids=["INBOX", "CATEGORY_PERSONAL"])
    assert not matches(["personal"], label_ids=["INBOX", "CATEGORY_PROMOTIONS"])
    assert not matches(["personal"], label_ids=["INBOX"], list_id="<list.example.com>")
    assert matches(["updates"], label_ids=["INBOX", "CATEGORY_UPDATES"])
    assert not matches(["important"], label_ids=["INBOX", "IMPORTANT", "CATEGORY_UPDATES"])
    assert matches(["promotions"], label_ids=["INBOX", "CATEGORY_PROMOTIONS"])
    assert matches(["social"], label_ids=["INBOX", "CATEGORY_SOCIAL"])
    assert matches(["forums"], label_ids=["INBOX", "CATEGORY_FORUMS"])
    assert matches(["newsletters"], label_ids=["INBOX", "CATEGORY_PROMOTIONS"], list_unsubscribe="<https://n.co/u>")
    assert matches(["promotions", "updates"], label_ids=["INBOX", "CATEGORY_UPDATES"])
    # Never: outside the inbox, or a sender that failed authentication.
    assert not matches(["updates"], label_ids=["CATEGORY_UPDATES"])
    assert not matches(["updates"], label_ids=["INBOX", "CATEGORY_UPDATES"], sender_authenticated=False)


def testChosenCategoriesDecideWhichMailAlerts(client, telegram):
    user = createUser()
    with database.sessionScope() as session:
        accountId = createGmailAccount(session, user.id, "me@work.co").id
    linkChat(client, user)
    data = client.patch("/api/telegram", json={"alert_categories": ["updates", "updates", "newsletters"]}, headers=user.headers).json()["data"]
    assert data["alert_categories"] == ["updates", "newsletters"]
    assert data["alerts_enabled"] is True  # left out: unchanged

    emails = [
        notifierEmail(external_id="imp", subject="Board meeting", label_ids=["INBOX", "IMPORTANT"]),
        notifierEmail(external_id="upd", subject="Your receipt", label_ids=["INBOX", "CATEGORY_UPDATES"]),
        notifierEmail(external_id="news", subject="Weekly", label_ids=["INBOX", "CATEGORY_PROMOTIONS"], list_id="<w.co>"),
        notifierEmail(external_id="sale", subject="Sale", label_ids=["INBOX", "CATEGORY_PROMOTIONS"]),
    ]
    telegram.clear()
    with database.sessionScope() as session:
        assert ImportantMailNotifier(session).notify(ConnectedAccountRepository(session).findById(accountId), emails) == 2
    texts = sentTexts(telegram)
    assert any("Your receipt" in text for text in texts) and any("Weekly" in text for text in texts)
    assert not any("Board meeting" in text or "Sale" in text for text in texts)


def testCategoriesAreValidated(client, telegram):
    user = createUser()
    assert client.patch("/api/telegram", json={"alert_categories": []}, headers=user.headers).status_code == 422
    assert client.patch("/api/telegram", json={"alert_categories": ["spam"]}, headers=user.headers).status_code == 422
    assert client.get("/api/telegram", headers=user.headers).json()["data"]["alert_categories"] == ["important"]


def testImportantPeopleAndTopicsAlertWhateverTheCategory():
    def alerts(senders=(), topics=(), **fields):
        return ImportantMailNotifier.isImportant(
            notifierEmail(**fields), [AlertCategory.IMPORTANT], senders=list(senders), topics=list(topics)
        )

    promo = ["INBOX", "CATEGORY_PROMOTIONS"]
    assert not alerts(label_ids=promo)
    assert alerts(senders=["boss@work.co"], label_ids=promo)  # sender is "Boss <boss@work.co>"
    assert not alerts(senders=["other@work.co"], label_ids=promo)
    assert alerts(topics=["football"], label_ids=promo, subject="Champions League tonight")
    assert alerts(topics=["school"], label_ids=promo, subject="Hi", raw_body="Your exam is on Monday")
    assert alerts(topics=["tech"], label_ids=promo, subject="Nouveau cours d'intelligence artificielle")
    assert not alerts(topics=["tech"], label_ids=promo, subject="He said hello")  # "ai" is a whole word only
    assert alerts(topics=["board game night"], label_ids=promo, subject="Board Game Night on Friday")
    assert not alerts(topics=["events"], label_ids=["CATEGORY_PROMOTIONS"], subject="Conference")  # not in the inbox
    assert not alerts(senders=["boss@work.co"], label_ids=promo, sender_authenticated=False)


def testPeopleAndTopicsAreSavedNormalized(client, telegram):
    user = createUser()
    body = {"important_senders": ["Ana <Ana@Mail.co>", "ana@mail.co", "bob@x.org"], "important_topics": ["  Football ", "Board  game night", "football"]}
    data = client.patch("/api/telegram", json=body, headers=user.headers).json()["data"]
    assert data["important_senders"] == ["ana@mail.co", "bob@x.org"]
    assert data["important_topics"] == ["football", "board game night"]
    assert data["alert_categories"] == ["important"]  # untouched
    assert client.patch("/api/telegram", json={"important_senders": ["not an address"]}, headers=user.headers).status_code == 422
    assert client.patch("/api/telegram", json={"important_topics": ["x"]}, headers=user.headers).status_code == 422
    assert client.patch("/api/telegram", json={"important_topics": ["t" + str(i) for i in range(21)]}, headers=user.headers).status_code == 422


def testSenderSuggestionsAreThePeopleWhoWriteMost(client):
    user = createUser("me@example.com")
    with database.sessionScope() as session:
        accountId = createGmailAccount(session, user.id, "me@example.com").id
    rows = [
        ("Ana <ana@mail.co>", None), ("ana@mail.co", None), ("Ana Lopez <ANA@mail.co>", None),
        ("Bob <bob@x.org>", None), ("News <news@n.co>", "<https://n.co/u>"), ("me@example.com", None),
    ]
    with database.sessionScope() as session:
        for index, (sender, unsubscribe) in enumerate(rows):
            session.add(Email(user_id=user.id, account_id=accountId, external_id=f"s{index}", sender=sender, subject="Hi",
                              raw_body="x", list_unsubscribe=unsubscribe, sent_at=datetime.now(timezone.utc)))
    data = client.get("/api/telegram/senders", headers=user.headers).json()["data"]
    assert data == [
        {"address": "ana@mail.co", "name": "Ana", "email_count": 3},
        {"address": "bob@x.org", "name": "Bob", "email_count": 1},
    ]
    stranger = createUser("stranger@example.com")
    assert client.get("/api/telegram/senders", headers=stranger.headers).json()["data"] == []
