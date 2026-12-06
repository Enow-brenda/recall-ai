import threading
import time
from datetime import datetime, timedelta, timezone

from app.core.database import database
from app.modules.chat.services.chatCommandService import ChatCommandService
from app.modules.chat.services.llmService import LlmService
from app.modules.telegram.services import telegramClient
from app.modules.telegram.services.telegramClient import TelegramClient
from tests.support import createGmailAccount, createUser
from tests.testTelegram import CHAT_ID, addEmail, findLink, linkChat, post, sentTexts, telegram, update  # noqa: F401


def ask(client, user, message: str) -> dict:
    response = client.post("/api/chat", json={"message": message}, headers=user.headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


def usage(client, user) -> int:
    return client.get("/api/users/me", headers=user.headers).json()["data"]["plan_usage"]


# typing indicator


def testTypingIsResentUntilTheReplyIsReady(monkeypatch):
    monkeypatch.setattr(telegramClient, "TYPING_REFRESH_SECONDS", 0.05)
    actions = []
    monkeypatch.setattr(TelegramClient, "call", lambda self, method, payload: actions.append(method) or {})
    with TelegramClient("token").keepTyping(CHAT_ID):
        time.sleep(0.3)
    sentWhileWorking = len(actions)
    time.sleep(0.15)
    assert sentWhileWorking >= 3 and set(actions) == {"sendChatAction"}
    assert len(actions) == sentWhileWorking  # stops with the reply
    assert not [thread for thread in threading.enumerate() if thread.name.startswith("telegram-typing")]


def testTelegramAnswersShowTyping(client, telegram, monkeypatch):
    monkeypatch.setattr(LlmService, "summarizeDigest", lambda self, sources: "")
    user = createUser()
    linkChat(client, user)
    post(client, update("/digest"))
    methods = [method for method, _ in telegram]
    assert methods.index("sendChatAction") < len(methods) - 1 and methods[-1] == "sendMessage"


# commands in the web chat


def testCommandsAreRecognised():
    assert ChatCommandService.isCommand("/digest") and ChatCommandService.isCommand("  /help")
    assert not ChatCommandService.isCommand("/") and not ChatCommandService.isCommand("/ digest")
    assert not ChatCommandService.isCommand("what is 1/2?")


def testDigestInTheWebChatCitesTheImportantMail(client, monkeypatch):
    monkeypatch.setattr(LlmService, "summarizeDigest", lambda self, sources: "• Sign the contract\n• Pay the bill")
    user = createUser()
    with database.sessionScope() as session:
        accountId = createGmailAccount(session, user.id, "me@work.co").id
    now = datetime.now(timezone.utc)
    addEmail(user.id, accountId, external_id="e1", subject="Contract to sign", label_ids=["INBOX", "IMPORTANT"], sent_at=now - timedelta(hours=1))
    addEmail(user.id, accountId, external_id="e2", subject="News", label_ids=["INBOX"], list_id="news.co", sent_at=now - timedelta(hours=2))

    data = ask(client, user, "/digest")
    content = data["message"]["content"]
    assert "**Your daily digest**" in content and "**2 new emails**" in content
    assert "- Sign the contract\n- Pay the bill" in content
    assert "- Contract to sign [1]" in content and "1 newsletter" in content
    sources = data["message"]["sources"]
    assert [source["subject"] for source in sources] == ["Contract to sign"]
    assert sources[0]["url"].endswith("#all/e1")
    assert usage(client, user) == 0  # commands are free


def testHelpAndUnknownCommandsListTheCommands(client):
    user = createUser()
    assert "`/digest`" in ask(client, user, "/help")["message"]["content"]
    assert "`/alerts on`" in ask(client, user, "/whatever")["message"]["content"]


def testSwitchesNeedTelegramThenChangeIt(client, telegram):
    user = createUser()
    assert "Connect Telegram" in ask(client, user, "/digest on")["message"]["content"]

    linkChat(client, user)
    assert "digest is **on**" in ask(client, user, "/digest on")["message"]["content"]
    assert findLink(user.id).digest_enabled is True
    ask(client, user, "/alerts off")
    assert findLink(user.id).alerts_enabled is False
