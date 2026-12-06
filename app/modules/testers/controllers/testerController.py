from fastapi import Request
from sqlalchemy.orm import Session

from app.core.dto.apiResponseDto import ApiResponseDto
from app.modules.support.services.rateLimiter import RateLimiter
from app.modules.testers.dto.testerRequestDto import JoinTestTeamDto
from app.modules.testers.services.testerRequestService import TesterRequestService

MAX_REQUESTS_PER_HOUR = 5
SECONDS_PER_HOUR = 3600
UNKNOWN_CLIENT = "unknown"

joinRateLimiter = RateLimiter(MAX_REQUESTS_PER_HOUR, SECONDS_PER_HOUR)


class TesterController:
    def __init__(self, session: Session):
        self.testers = TesterRequestService(session)

    def join(self, request: JoinTestTeamDto, httpRequest: Request) -> ApiResponseDto:
        joinRateLimiter.check(httpRequest.client.host if httpRequest.client else UNKNOWN_CLIENT)
        self.testers.join(request)
        return ApiResponseDto.ok(None, "Request received")
