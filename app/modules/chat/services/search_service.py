"""Semantic search over a user's emails and attachment text.

Both vector columns share one space (1536 dimensions). The question is
embedded as a query and matched by cosine distance over the HNSW index.
Never raises: a question that can't be embedded returns no hits.
"""
import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.chat.dto.source_dto import SourceType
from app.modules.mail.models.attachment import Attachment
from app.modules.mail.models.email import Email
from app.modules.mail.services.embedding_service import EmbeddingService, EmbeddingTask

DEFAULT_RESULT_COUNT = 5


@dataclass
class SearchHit:
    type: SourceType
    email: Email
    attachment: Attachment | None
    distance: float


class SearchService:
    def __init__(self, session: Session):
        self.session = session
        self.embeddings = EmbeddingService()

    def search(
        self,
        userId: uuid.UUID,
        question: str,
        accountIds: Sequence[uuid.UUID] | None = None,
        limit: int = DEFAULT_RESULT_COUNT,
        minSimilarity: float | None = None,
    ) -> list[SearchHit]:
        """Up to `limit` hits, closest first. Hits below `minSimilarity` are dropped."""
        vector = self.embeddings.embedText(question, EmbeddingTask.QUERY)
        if not vector:
            return []

        emailDistance = Email.embedding.cosine_distance(vector)
        attachmentDistance = Attachment.embedding.cosine_distance(vector)
        emailFilters = [Email.user_id == userId, Email.embedding.isnot(None)]
        attachmentFilters = [Email.user_id == userId, Attachment.embedding.isnot(None)]
        if accountIds:
            emailFilters.append(Email.account_id.in_(accountIds))
            attachmentFilters.append(Email.account_id.in_(accountIds))
        if minSimilarity is not None:
            maxDistance = 1.0 - minSimilarity
            emailFilters.append(emailDistance <= maxDistance)
            attachmentFilters.append(attachmentDistance <= maxDistance)

        emailRows = self.session.execute(
            select(Email, emailDistance.label("distance")).where(*emailFilters).order_by("distance").limit(limit)
        ).all()
        attachmentRows = self.session.execute(
            select(Attachment, Email, attachmentDistance.label("distance"))
            .join(Email, Attachment.email_id == Email.id)
            .where(*attachmentFilters)
            .order_by("distance")
            .limit(limit)
        ).all()

        hits = [SearchHit(SourceType.EMAIL, email, None, float(distance)) for email, distance in emailRows]
        hits += [
            SearchHit(SourceType.ATTACHMENT, email, attachment, float(distance))
            for attachment, email, distance in attachmentRows
        ]
        hits.sort(key=lambda hit: hit.distance)
        return hits[:limit]
