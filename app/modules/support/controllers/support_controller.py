import logging
import smtplib

from fastapi import Request

from app.core.dto.api_response_dto import ApiResponseDto
from app.core.exceptions import BadGatewayError, ServiceUnavailableError
from app.modules.support.dto.support_request_dto import SupportRequestDto
from app.modules.support.services.rate_limiter import RateLimiter
from app.modules.support.services.support_mail_service import SmtpNotConfiguredError, SupportMailService

logger = logging.getLogger(__name__)

MAX_MESSAGES_PER_HOUR = 5
SECONDS_PER_HOUR = 3600
UNKNOWN_CLIENT = "unknown"

supportRateLimiter = RateLimiter(MAX_MESSAGES_PER_HOUR, SECONDS_PER_HOUR)


class SupportController:
    def __init__(self):
        self.mail = SupportMailService()

    def send(self, request: SupportRequestDto, httpRequest: Request) -> ApiResponseDto:
        supportRateLimiter.check(httpRequest.client.host if httpRequest.client else UNKNOWN_CLIENT)
        # Sent inline so the response reflects the real outcome.
        try:
            self.mail.send(request)
        except SmtpNotConfiguredError as exc:
            logger.error("Support email misconfigured: %s", exc)
            raise ServiceUnavailableError("Support email is not configured on the server.") from exc
        except (smtplib.SMTPException, OSError) as exc:
            # SMTPException: protocol/auth errors. OSError: connect/DNS/network failures.
            logger.exception("Sending support email failed")
            raise BadGatewayError("Could not send your message — please try again shortly.") from exc
        return ApiResponseDto.ok(None, "Message sent")
