"""Editing, deleting, attachments and voice input in chat."""
import pytest

from app.modules.chat.services.llmService import LlmService
from tests.support import createUser
from tests.testChat import ask, fakeLlm, usage, userWithEmails  # noqa: F401  (fixture re-export)

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"0" * 32


def messages(client, user, conversationId):
    return client.get(f"/api/conversations/{conversationId}", headers=user.headers).json()["data"]


def upload(client, user, name="photo.png", data=PNG_BYTES, contentType="image/png"):
    return client.post("/api/chat/uploads", headers=user.headers, files={"file": (name, data, contentType)})


def testReplyIncludesTheStoredQuestionWithItsTime(client, fakeLlm):
    user = userWithEmails()
    data = ask(client, user, "which invoices did studio send?").json()["data"]
    assert data["question"]["direction"] == "user"
    assert data["question"]["content"] == "which invoices did studio send?"
    assert data["question"]["created_at"] <= data["message"]["created_at"]
    assert data["question"]["edited_at"] is None


def testEditingAQuestionAnswersAgainAndDropsLaterTurns(client, fakeLlm):
    user = userWithEmails()
    first = ask(client, user, "which invoices did studio send?").json()["data"]
    conversationId = first["conversation"]["id"]
    ask(client, user, "and when?", conversationId)
    assert len(messages(client, user, conversationId)) == 4

    fakeLlm["text"] = "Invoice B [1]."
    response = client.patch(
        f"/api/conversations/{conversationId}/messages/{first['question']['id']}",
        headers=user.headers,
        json={"content": "only invoice B please"},
    )
    assert response.status_code == 200
    edited = response.json()["data"]
    assert edited["question"]["content"] == "only invoice B please"
    assert edited["question"]["edited_at"] is not None
    assert edited["message"]["content"] == "Invoice B [1]."
    assert edited["conversation"]["title"] == "only invoice B please"

    stored = messages(client, user, conversationId)
    assert [m["content"] for m in stored] == ["only invoice B please", "Invoice B [1]."]


def testOnlyYourOwnQuestionsCanBeEdited(client, fakeLlm):
    user, stranger = userWithEmails(), createUser("stranger@example.com")
    data = ask(client, user, "which invoices did studio send?").json()["data"]
    conversationId = data["conversation"]["id"]
    url = f"/api/conversations/{conversationId}/messages"
    assert client.patch(f"{url}/{data['message']['id']}", headers=user.headers, json={"content": "x"}).status_code == 400
    assert client.patch(f"{url}/{data['question']['id']}", headers=stranger.headers, json={"content": "x"}).status_code == 404
    assert client.patch(f"{url}/{data['question']['id']}", headers=user.headers, json={"content": "  "}).status_code == 400


def testDeletingAQuestionAlsoDeletesItsAnswer(client, fakeLlm):
    user = userWithEmails()
    first = ask(client, user, "which invoices did studio send?").json()["data"]
    conversationId = first["conversation"]["id"]
    second = ask(client, user, "and when?", conversationId).json()["data"]

    response = client.delete(f"/api/conversations/{conversationId}/messages/{first['question']['id']}", headers=user.headers)
    assert response.status_code == 200
    assert set(response.json()["data"]["deleted_ids"]) == {first["question"]["id"], first["message"]["id"]}
    assert [m["id"] for m in messages(client, user, conversationId)] == [second["question"]["id"], second["message"]["id"]]

    # An answer on its own.
    client.delete(f"/api/conversations/{conversationId}/messages/{second['message']['id']}", headers=user.headers)
    assert [m["id"] for m in messages(client, user, conversationId)] == [second["question"]["id"]]


def testStrangersCannotDeleteMessages(client, fakeLlm):
    user, stranger = userWithEmails(), createUser("stranger@example.com")
    data = ask(client, user, "which invoices did studio send?").json()["data"]
    url = f"/api/conversations/{data['conversation']['id']}/messages/{data['question']['id']}"
    assert client.delete(url, headers=stranger.headers).status_code == 404
    assert len(messages(client, user, data["conversation"]["id"])) == 2


def testImageIsUploadedSentToTheModelAndServedToItsOwnerOnly(client, fakeLlm):
    user, stranger = userWithEmails(), createUser("stranger@example.com")
    uploaded = upload(client, user).json()["data"]
    assert uploaded["is_image"] is True
    assert uploaded["mime_type"] == "image/png"

    fakeLlm["text"] = "A receipt."
    data = client.post(
        "/api/chat", headers=user.headers, json={"message": "", "attachment_ids": [uploaded["id"]]}
    ).json()["data"]
    assert data["message"]["content"] == "A receipt."
    assert data["question"]["attachments"][0]["filename"] == "photo.png"
    assert data["conversation"]["title"] == "photo.png"
    sent = fakeLlm["attachments"][0]
    assert sent.data == PNG_BYTES and sent.mimeType == "image/png"
    assert usage(user.id) == 1

    assert client.get(uploaded["url"], headers=user.headers).content == PNG_BYTES
    assert client.get(uploaded["url"], headers=stranger.headers).status_code == 404
    # A sent upload can't be attached a second time.
    again = client.post("/api/chat", headers=user.headers, json={"message": "x", "attachment_ids": [uploaded["id"]]})
    assert again.status_code == 400


def testTextFileIsReadAsText(client, fakeLlm):
    user = userWithEmails()
    uploaded = upload(client, user, "notes.txt", b"Meeting on Friday", "text/plain").json()["data"]
    client.post("/api/chat", headers=user.headers, json={"message": "summarise", "attachment_ids": [uploaded["id"]]})
    assert fakeLlm["attachments"][0].text == "Meeting on Friday"


@pytest.mark.parametrize("name", ["page.html", "drawing.svg", "run.exe"])
def testUnsafeFileTypesAreRefused(client, name):
    user = createUser()
    assert upload(client, user, name, b"<script>alert(1)</script>", "text/html").status_code == 400


def testEmptyMessageWithoutFilesIsRefused(client, fakeLlm):
    user = createUser()
    assert client.post("/api/chat", headers=user.headers, json={"message": "  "}).status_code == 400


def testVoiceIsTranscribed(client, monkeypatch):
    user = createUser()
    monkeypatch.setattr(LlmService, "transcribe", lambda self, audio, mimeType: "find the lease")
    response = client.post(
        "/api/chat/transcribe", headers=user.headers, files={"audio": ("voice.webm", b"fake-audio", "audio/webm;codecs=opus")}
    )
    assert response.status_code == 200
    assert response.json()["data"]["text"] == "find the lease"
    bad = client.post("/api/chat/transcribe", headers=user.headers, files={"audio": ("x.txt", b"x", "text/plain")})
    assert bad.status_code == 400
