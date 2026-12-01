from collections.abc import Sequence

from app.modules.mail.models.email import Email
from app.modules.mail.services.embeddingService import EmbeddingService, EmbeddingTask


class EmailEmbedder:
    """Embeds parsed emails and their attachment text in batched API calls."""

    def __init__(self):
        self.embeddings = EmbeddingService()

    def embedAll(self, emails: Sequence[Email]) -> None:
        targets = []  # (object to fill, text to embed)
        for email in emails:
            targets.append((email, self.emailText(email)))
            for attachment in email.attachments:
                if attachment.extracted_text:
                    targets.append((attachment, attachment.extracted_text))
        if not targets:
            return
        vectors = self.embeddings.embedTexts([text for _, text in targets], EmbeddingTask.DOCUMENT)
        for (target, _), vector in zip(targets, vectors):
            target.embedding = vector

    @staticmethod
    def emailText(email: Email) -> str:
        return f"{email.subject or ''}\n\n{email.raw_body or ''}"
