import uuid
from datetime import datetime, timezone

from app.core.database import database
from app.modules.mail.models.attachment import Attachment
from app.modules.mail.models.email import Email
from app.modules.mail.models.link import Link
from tests.support import createGmailAccount, createUser

SENT_AT = datetime(2026, 12, 5, 9, 30, tzinfo=timezone.utc)


def addEmail(user, body="Hi,\nthe invoice is attached.\nThanks", withAttachment=True):
    with database.sessionScope() as session:
        accountId = createGmailAccount(session, user.id, user.email).id
        email = Email(
            user_id=user.id,
            account_id=accountId,
            external_id="msg-1",
            sender="Studio <billing@studio.co>",
            subject="Invoice December",
            raw_body=body,
            sent_at=SENT_AT,
        )
        if withAttachment:
            email.attachments = [Attachment(filename="invoice.pdf", mime_type="application/pdf", size_bytes=2048)]
        email.links = [Link(url="https://studio.co/invoice", domain="studio.co")]
        session.add(email)
        session.flush()
        return email.id, (email.attachments[0].id if withAttachment else None)


def testReadsTheWholeEmailBehindASource(client):
    user = createUser()
    emailId, _ = addEmail(user)

    response = client.get(f"/api/emails/{emailId}", headers=user.headers)

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["subject"] == "Invoice December"
    assert data["sender"] == "Studio <billing@studio.co>"
    assert data["body"] == "Hi,\nthe invoice is attached.\nThanks"
    assert data["body_format"] == "text"
    assert data["url"] == "https://mail.google.com/mail/u/0/#all/msg-1"
    assert data["account_label"] == user.email
    assert [item["filename"] for item in data["attachments"]] == ["invoice.pdf"]
    assert data["links"] == [{"url": "https://studio.co/invoice", "domain": "studio.co"}]
    assert data["focus_attachment_id"] is None


def testAnAttachmentSourceOpensItsEmail(client):
    user = createUser()
    emailId, attachmentId = addEmail(user)

    data = client.get(f"/api/emails/{attachmentId}", headers=user.headers).json()["data"]

    assert data["id"] == str(emailId)
    assert data["focus_attachment_id"] == str(attachmentId)


def testHtmlBodiesAreMarkedAsHtml(client):
    user = createUser()
    emailId, _ = addEmail(user, body="<div><p>Hello</p></div>", withAttachment=False)

    data = client.get(f"/api/emails/{emailId}", headers=user.headers).json()["data"]

    assert data["body_format"] == "html"


def testOtherUsersCannotReadTheEmail(client):
    owner = createUser("owner@example.com")
    emailId, _ = addEmail(owner)
    stranger = createUser("stranger@example.com")

    assert client.get(f"/api/emails/{emailId}", headers=stranger.headers).status_code == 404
    assert client.get(f"/api/emails/{uuid.uuid4()}", headers=owner.headers).status_code == 404


def testReadingAnEmailNeedsSignIn(client):
    assert client.get(f"/api/emails/{uuid.uuid4()}").status_code == 401
