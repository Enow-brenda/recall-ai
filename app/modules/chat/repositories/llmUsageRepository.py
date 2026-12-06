import uuid

from sqlalchemy.orm import Session

from app.modules.chat.models.llmUsage import LlmPurpose, LlmUsage
from app.modules.chat.services.llmService import LlmService


class LlmUsageRepository:
    def __init__(self, session: Session):
        self.session = session

    def record(self, userId: uuid.UUID | None, purpose: LlmPurpose, llm: LlmService) -> None:
        """Saves the tokens `llm` used so far, then starts its count again. Nothing when it used none."""
        if llm.tokensUsed <= 0:
            return
        self.session.add(LlmUsage(user_id=userId, purpose=purpose, tokens=llm.tokensUsed))
        llm.tokensUsed = 0
