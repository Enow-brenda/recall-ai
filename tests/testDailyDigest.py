from datetime import datetime, timedelta, timezone

from app.core.database import database
from app.modules.chat.services.llmService import LlmService
from app.modules.telegram.models.telegramLink import TelegramLink
from app.modules.telegram.repositories.telegramLinkRepository import TelegramLinkRepository
from app.modules.telegram.services.dailyDigestService import DailyDigestService
from tests.support import createGmailAccount, createUser
from tests.testTelegram import CHAT_ID, addEmail, findLink, linkChat, post, sentTexts, telegram, update  # noqa: F401

INBOX_IMPORTANT = ["INBOX", "IMPORTANT"]


def digestLink(**fields) -> TelegramLink:
    values = dict(chat_id=CHAT_ID, digest_enabled=True, digest_hour=8, time_zone="Africa/Douala")
    values.update(fields)
    return TelegramLink(**values)


def at(isoTime: str) -> datetime:
    return datetime.fromisoformat(isoTime)


# when it is due


def testTheDigestIsDueOnceAtTheUsersOwnHour():
    link = digestLink()  # Douala is UTC+1: 08:00 there is 07:00 UTC
    assert not DailyDigestService.isDue(link, at("2026-12-06T06:59:00+00:00"))
    assert DailyDigestService.isDue(link, at("2026-12-06T07:00:00+00:00"))
    assert DailyDigestService.isDue(link, at("2026-12-06T09:30:00+00:00"))
    assert not DailyDigestService.isDue(link, at("2026-12-06T10:30:00+00:00"))  # too late: wait for tomorrow

    link.digest_sent_at = at("2026-12-06T07:05:00+00:00")
    assert not DailyDigestService.isDue(link, at("2026-12-06T07:10:00+00:00"))
    assert DailyDigestService.isDue(link, at("2026-12-07T07:01:00+00:00"))


def testAnUnknownTimeZoneFallsBackToUtc():
    link = digestLink(time_zone="Mars/Olympus")
    assert DailyDigestService.isDue(link, at("2026-12-06T08:00:00+00:00"))


# what it says


def setUpInbox(client):
    user = createUser()
    with database.sessionScope() as session:
        accountId = createGmailAccount(session, user.id, "me@work.co").id
    linkChat(client, user)
    now = datetime.now(timezone.utc)
    addEmail(user.id, accountId, external_id="e1", subject="Contract to sign", sender="Boss <boss@work.co>", label_ids=INBOX_IMPORTANT, sent_at=now - timedelta(hours=2))
    addEmail(user.id, accountId, external_id="e2", subject="Weekly news", label_ids=["INBOX"], list_id="news.co", sent_at=now - timedelta(hours=3))
    addEmail(user.id, accountId, external_id="e3", subject="Sale!", label_ids=["INBOX", "CATEGORY_PROMOTIONS"], sent_at=now - timedelta(hours=4))
    addEmail(user.id, accountId, external_id="e4", subject="Old news", label_ids=INBOX_IMPORTANT, sent_at=now - timedelta(days=3))
    addEmail(user.id, accountId, external_id="e5", subject="Archived", label_ids=["IMPORTANT"], sent_at=now - timedelta(hours=1))
    addEmail(user.id, accountId, external_id="e6", subject="Spoofed", label_ids=INBOX_IMPORTANT, sender_authenticated=False, sent_at=now)
    return user


def testTheDigestSummarizesTheLastDay(client, telegram, monkeypatch):
    seen = []
    monkeypatch.setattr(LlmService, "summarizeDigest", lambda self, sources: seen.extend(sources) or "• Sign the <contract> from Boss\n\n• Reply to Ana")
    user = setUpInbox(client)
    with database.sessionScope() as session:
        link = TelegramLinkRepository(session).findForUser(user.id)
        assert DailyDigestService(session).send(link)

    text = sentTexts(telegram)[-1]
    assert "Your daily digest" in text
    assert "3 new emails" in text  # not the old, archived or spoofed ones
    assert "• Sign the &lt;contract&gt; from Boss\n• Reply to Ana" in text
    assert "Important (1)" in text and "Contract to sign" in text and "#all/e1" in text
    assert "1 newsletter · 1 promotion" in text
    assert [source.subject for source in seen] == ["Contract to sign"]


def testTheDigestStillGoesOutWhenTheAiFails(client, telegram, monkeypatch):
    def failing(self, sources):
        raise RuntimeError("quota")

    monkeypatch.setattr(LlmService, "summarizeDigest", failing)
    user = setUpInbox(client)
    with database.sessionScope() as session:
        DailyDigestService(session).send(TelegramLinkRepository(session).findForUser(user.id))
    text = sentTexts(telegram)[-1]
    assert "Important (1)" in text and "What needs you" not in text


def testAQuietDayGetsAShortDigest(client, telegram):
    user = createUser()
    linkChat(client, user)
    with database.sessionScope() as session:
        DailyDigestService(session).send(TelegramLinkRepository(session).findForUser(user.id))
    assert "No new mail in the last 24 hours" in sentTexts(telegram)[-1]


def testDueDigestsAreSentOnceAndOnlyWhenSwitchedOn(client, telegram, monkeypatch):
    monkeypatch.setattr(LlmService, "summarizeDigest", lambda self, sources: "")
    user = createUser()
    linkChat(client, user)
    now = datetime.now(timezone.utc)
    with database.sessionScope() as session:
        assert DailyDigestService(session).sendDue(now) == 0  # off by default
        link = TelegramLinkRepository(session).findForUser(user.id)
        link.digest_enabled, link.time_zone, link.digest_hour = True, "UTC", now.hour
    with database.sessionScope() as session:
        assert DailyDigestService(session).sendDue(now) == 1
    with database.sessionScope() as session:
        assert DailyDigestService(session).sendDue(now + timedelta(minutes=5)) == 0
    assert findLink(user.id).digest_sent_at is not None


# settings and the bot


def testDigestSettingsAreSavedAndValidated(client, telegram):
    user = createUser()
    linkChat(client, user)
    saved = client.patch(
        "/api/telegram", json={"digest_enabled": True, "digest_hour": 7, "time_zone": "Europe/Paris"}, headers=user.headers
    ).json()["data"]
    assert (saved["digest_enabled"], saved["digest_hour"], saved["time_zone"]) == (True, 7, "Europe/Paris")
    assert client.patch("/api/telegram", json={"digest_hour": 24}, headers=user.headers).status_code == 422
    assert client.patch("/api/telegram", json={"time_zone": "Nowhere/Land"}, headers=user.headers).status_code == 422


def testDigestCommandSendsOneNowOrSwitchesIt(client, telegram, monkeypatch):
    monkeypatch.setattr(LlmService, "summarizeDigest", lambda self, sources: "")
    user = createUser()
    linkChat(client, user)

    post(client, update("/digest on"))
    assert "daily digest is <b>on</b>" in sentTexts(telegram)[-1]
    assert findLink(user.id).digest_enabled is True
    post(client, update("/digest off"))
    assert findLink(user.id).digest_enabled is False

    post(client, update("/digest"))
    assert "Your daily digest" in sentTexts(telegram)[-1]
