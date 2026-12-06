import uuid

from sqlalchemy import case, select
from sqlalchemy.orm import Session

from app.modules.testers.models.testerRequest import TesterRequest, TesterRequestStatus


class TesterRequestRepository:
    def __init__(self, session: Session):
        self.session = session

    def findById(self, requestId: uuid.UUID) -> TesterRequest | None:
        return self.session.get(TesterRequest, requestId)

    def findByEmail(self, email: str) -> TesterRequest | None:
        return self.session.scalars(select(TesterRequest).where(TesterRequest.email == email)).first()

    def listAll(self) -> list[TesterRequest]:
        """Pending first, then newest first."""
        pendingFirst = case((TesterRequest.status == TesterRequestStatus.PENDING, 0), else_=1)
        return list(self.session.scalars(select(TesterRequest).order_by(pendingFirst, TesterRequest.created_at.desc())))

    def add(self, request: TesterRequest) -> TesterRequest:
        self.session.add(request)
        return request
