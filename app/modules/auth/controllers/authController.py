import secrets

from fastapi import Request
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.core.dto.apiResponseDto import ApiResponseDto
from app.core.exceptions import AuthenticationError, InvalidRequestError
from app.modules.accounts.repositories.connectedAccountRepository import ConnectedAccountRepository
from app.modules.auth.constants import (
    FRONTEND_AFTER_CONNECT_PATH,
    FRONTEND_AFTER_LOGIN_PATH,
    OAUTH_INTENT_COOKIE,
    OAUTH_STATE_COOKIE,
)
from app.modules.auth.dependencies import getOptionalUser
from app.modules.auth.dto.currentUserDto import CurrentUserDto
from app.modules.auth.dto.oauthIntentDto import OAuthIntentDto, OAuthMode
from app.modules.auth.services.googleOauthService import GoogleOAuthService
from app.modules.auth.services.loginService import LoginService
from app.modules.auth.services.sessionService import SessionService
from app.modules.jobs.services.jobQueue import JobQueue
from app.modules.users.models.user import User

STATE_BYTES = 32


class AuthController:
    def __init__(self, session: Session | None = None):
        self.session = session
        self.google = GoogleOAuthService()
        self.sessions = SessionService()
        self.accounts = ConnectedAccountRepository(session) if session is not None else None

    def login(self) -> RedirectResponse:
        state = secrets.token_urlsafe(STATE_BYTES)
        response = RedirectResponse(self.google.buildAuthUrl(state))
        self.sessions.setOAuthCookies(response, state, OAuthIntentDto(mode=OAuthMode.LOGIN))
        return response

    def callback(self, request: Request, code: str, state: str) -> RedirectResponse:
        if request.cookies.get(OAUTH_STATE_COOKIE) != state:
            raise InvalidRequestError("OAuth state mismatch")
        tokens = self.google.exchangeCode(code)
        info = self.google.fetchUserInfo(tokens.access_token)
        intent = OAuthIntentDto.fromCookie(request.cookies.get(OAUTH_INTENT_COOKIE))
        currentUser = getOptionalUser(request, self.session)
        login = LoginService(self.session)

        if intent.mode == OAuthMode.CONNECT:
            # A signed-in user is adding another inbox: keep their session.
            if currentUser is None:
                raise AuthenticationError("Log in before connecting an account")
            user = login.resolveLogin(tokens, info, currentUser)
            connected = [account for account in self.accounts.listActiveForUser(user.id) if account.account_identifier == info.email]
            JobQueue(self.session).enqueueNewInboxes(connected)
            response = RedirectResponse(FRONTEND_AFTER_CONNECT_PATH)
        else:
            user = login.resolveLogin(tokens, info, currentUser)
            JobQueue(self.session).enqueueNewInboxes(self.accounts.listActiveForUser(user.id))
            response = RedirectResponse(FRONTEND_AFTER_LOGIN_PATH)
            self.sessions.setSessionCookie(response, self.sessions.createToken(user.id))

        self.sessions.clearOAuthCookies(response)
        return response

    def logout(self) -> JSONResponse:
        response = JSONResponse(content=ApiResponseDto.ok(None, "Logged out").model_dump())
        self.sessions.clearSessionCookie(response)
        return response

    def me(self, user: User) -> ApiResponseDto:
        return ApiResponseDto.ok(CurrentUserDto.fromModel(user))
