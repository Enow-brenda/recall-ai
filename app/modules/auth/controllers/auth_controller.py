import secrets

from fastapi import BackgroundTasks, Request
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.core.dto.api_response_dto import ApiResponseDto
from app.core.exceptions import AuthenticationError, InvalidRequestError
from app.modules.auth.constants import (
    FRONTEND_AFTER_CONNECT_PATH,
    FRONTEND_AFTER_LOGIN_PATH,
    OAUTH_INTENT_COOKIE,
    OAUTH_STATE_COOKIE,
)
from app.modules.auth.dependencies import getOptionalUser
from app.modules.auth.dto.current_user_dto import CurrentUserDto
from app.modules.auth.dto.oauth_intent_dto import OAuthIntentDto, OAuthMode
from app.modules.auth.services.google_oauth_service import GoogleOAuthService
from app.modules.auth.services.login_service import LoginService
from app.modules.auth.services.session_service import SessionService
from app.modules.mail.services.mail_sync_tasks import MailSyncTasks
from app.modules.users.models.user import User

STATE_BYTES = 32


class AuthController:
    def __init__(self, session: Session | None = None):
        self.session = session
        self.google = GoogleOAuthService()
        self.sessions = SessionService()

    def login(self) -> RedirectResponse:
        state = secrets.token_urlsafe(STATE_BYTES)
        response = RedirectResponse(self.google.buildAuthUrl(state))
        self.sessions.setOAuthCookies(response, state, OAuthIntentDto(mode=OAuthMode.LOGIN))
        return response

    def callback(self, request: Request, code: str, state: str, backgroundTasks: BackgroundTasks) -> RedirectResponse:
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
            backgroundTasks.add_task(MailSyncTasks.syncAccountByIdentifier, user.id, info.email)
            response = RedirectResponse(FRONTEND_AFTER_CONNECT_PATH)
        else:
            user = login.resolveLogin(tokens, info, currentUser)
            backgroundTasks.add_task(MailSyncTasks.syncActiveAccounts, user.id)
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
