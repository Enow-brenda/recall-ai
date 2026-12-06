import uuid

from sqlalchemy.orm import Session

from app.core.dto.apiResponseDto import ApiResponseDto
from app.modules.admin.services.adminStatsService import AdminStatsService
from app.modules.testers.dto.testerRequestDto import AcceptTesterDto
from app.modules.testers.services.testerRequestService import TesterRequestService


class AdminController:
    def __init__(self, session: Session):
        self.stats = AdminStatsService(session)
        self.testers = TesterRequestService(session)

    def overview(self) -> ApiResponseDto:
        return ApiResponseDto.ok(self.stats.overview())

    def testerRequests(self) -> ApiResponseDto:
        return ApiResponseDto.ok(self.testers.listAll())

    def acceptTester(self, requestId: uuid.UUID, request: AcceptTesterDto) -> ApiResponseDto:
        return ApiResponseDto.ok(self.testers.accept(requestId, request.note), "Accepted and emailed")

    def declineTester(self, requestId: uuid.UUID) -> ApiResponseDto:
        return ApiResponseDto.ok(self.testers.decline(requestId), "Declined")
