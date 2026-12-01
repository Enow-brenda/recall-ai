import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.dto.api_response_dto import ApiResponseDto
from app.core.exceptions import AppError

logger = logging.getLogger(__name__)

VALIDATION_STATUS = 422
INTERNAL_ERROR_STATUS = 500


def failureResponse(status: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content=ApiResponseDto.fail(status, message).model_dump())


def registerExceptionHandlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handleAppError(request: Request, exc: AppError) -> JSONResponse:
        return failureResponse(exc.status_code, exc.message)

    @app.exception_handler(HTTPException)
    async def handleHttpException(request: Request, exc: HTTPException) -> JSONResponse:
        detail = exc.detail if isinstance(exc.detail, str) else "Request failed"
        return failureResponse(exc.status_code, detail)

    @app.exception_handler(RequestValidationError)
    async def handleValidationError(request: Request, exc: RequestValidationError) -> JSONResponse:
        parts = []
        for err in exc.errors():
            field = ".".join(str(loc) for loc in err["loc"][1:]) or "request"
            parts.append(f"{field}: {err['msg']}")
        return failureResponse(VALIDATION_STATUS, "; ".join(parts))

    @app.exception_handler(Exception)
    async def handleUnexpected(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return failureResponse(INTERNAL_ERROR_STATUS, "Internal server error")
