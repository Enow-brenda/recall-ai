import secrets
import uuid

from fastapi import BackgroundTasks
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.dto.api_response_dto import ApiResponseDto
from app.modules.accounts.dto.account_dto import ConnectProviderDto, ConnectRedirectDto
from app.modules.accounts.services.account_service import AccountService
from app.modules.auth.dto.oauth_intent_dto import OAuthIntentDto, OAuthMode
from app.modules.auth.services.google_oauth_service import GoogleOAuthService
from app.modules.auth.services.session_service import SessionService
from app.modules.mail.services.mail_sync_tasks import MailSyncTasks
from app.modules.users.models.user import User

STATE_BYTES = 32


class AccountsController:
    def __init__(self, session: Session):
        self.session = session
        self.service = AccountService(session)

    def connect(self, request: ConnectProviderDto) -> JSONResponse:
        provider = self.service.requireActiveProvider(request.provider)
        state = secrets.token_urlsafe(STATE_BYTES)
        # Force consent so Google issues a fresh refresh token on every connect.
        url = GoogleOAuthService().buildAuthUrl(state, forceConsent=True)
        body = ApiResponseDto.ok(ConnectRedirectDto(redirect_url=url), "Connect flow started")
        response = JSONResponse(content=body.model_dump(mode="json"))
        intent = OAuthIntentDto(mode=OAuthMode.CONNECT, provider_key=provider.key)
        SessionService().setOAuthCookies(response, state, intent)
        return response

    def listAccounts(self, user: User) -> ApiResponseDto:
        return ApiResponseDto.ok(self.service.listAccounts(user.id))

    def listProviders(self) -> ApiResponseDto:
        return ApiResponseDto.ok(self.service.listProviders())

    def sync(self, accountId: uuid.UUID, user: User, backgroundTasks: BackgroundTasks) -> ApiResponseDto:
        self.service.requireOwnedAccount(accountId, user.id)
        # End the request transaction before the long background sync starts.
        self.session.commit()
        backgroundTasks.add_task(MailSyncTasks.syncAccountById, accountId)
        return ApiResponseDto.ok(None, "Sync started")

    def toggle(self, accountId: uuid.UUID, user: User) -> ApiResponseDto:
        return ApiResponseDto.ok(self.service.toggleAccount(accountId, user.id), "Account toggled")
