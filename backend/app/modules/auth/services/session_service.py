import uuid
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Request, Response

from app.core.config import settings
from app.core.exceptions import AuthenticationError
from app.modules.auth.constants import (
    OAUTH_COOKIE_MAX_AGE_SECONDS,
    OAUTH_INTENT_COOKIE,
    OAUTH_STATE_COOKIE,
    SECONDS_PER_DAY,
    SESSION_COOKIE,
)
from app.modules.auth.dto.oauth_intent_dto import OAuthIntentDto

BEARER_PREFIX = "Bearer "


class SessionService:
    """Signed session tokens and the cookies that carry them."""

    def createToken(self, userId: uuid.UUID) -> str:
        now = datetime.now(timezone.utc)
        payload = {"sub": str(userId), "iat": now, "exp": now + timedelta(days=settings.jwt_expire_days)}
        return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)

    def readUserId(self, request: Request) -> uuid.UUID:
        token = request.cookies.get(SESSION_COOKIE) or self._bearerToken(request)
        if not token:
            raise AuthenticationError()
        try:
            payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        except jwt.ExpiredSignatureError:
            raise AuthenticationError("Session expired") from None
        except jwt.InvalidTokenError:
            raise AuthenticationError("Invalid session") from None
        return uuid.UUID(payload["sub"])

    def setSessionCookie(self, response: Response, token: str) -> None:
        response.set_cookie(
            SESSION_COOKIE,
            token,
            max_age=settings.jwt_expire_days * SECONDS_PER_DAY,
            path="/",
            **self._cookieFlags(),
        )

    def clearSessionCookie(self, response: Response) -> None:
        response.delete_cookie(SESSION_COOKIE, path="/", **self._cookieFlags())

    def setOAuthCookies(self, response: Response, state: str, intent: OAuthIntentDto) -> None:
        for name, value in ((OAUTH_STATE_COOKIE, state), (OAUTH_INTENT_COOKIE, intent.toCookie())):
            response.set_cookie(name, value, max_age=OAUTH_COOKIE_MAX_AGE_SECONDS, path="/", **self._cookieFlags())

    def clearOAuthCookies(self, response: Response) -> None:
        for name in (OAUTH_STATE_COOKIE, OAUTH_INTENT_COOKIE):
            response.delete_cookie(name, path="/", **self._cookieFlags())

    @staticmethod
    def _cookieFlags() -> dict:
        return {"httponly": True, "secure": settings.cookieSecure(), "samesite": settings.auth_cookie_samesite}

    @staticmethod
    def _bearerToken(request: Request) -> str | None:
        # Fallback for API clients and testing; the browser uses the cookie.
        header = request.headers.get("Authorization", "")
        return header.removeprefix(BEARER_PREFIX).strip() or None
