from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.modules.accounts.models.connected_account import ConnectedAccount
from app.modules.accounts.models.oauth_credentials import OAuthCredentials
from app.modules.accounts.models.provider import Provider, ProviderKey
from app.modules.accounts.repositories.connected_account_repository import ConnectedAccountRepository
from app.modules.accounts.repositories.provider_repository import ProviderRepository
from app.modules.auth.dto.google_dto import GoogleTokensDto, GoogleUserInfoDto
from app.modules.users.models.plan import FREE_PLAN_NAME
from app.modules.users.models.user import User
from app.modules.users.repositories.plan_repository import PlanRepository
from app.modules.users.repositories.user_repository import UserRepository


class LoginService:
    """Turns a completed Google sign-in into a Recall user and Gmail account."""

    def __init__(self, session: Session):
        self.session = session
        self.users = UserRepository(session)
        self.plans = PlanRepository(session)
        self.providers = ProviderRepository(session)
        self.accounts = ConnectedAccountRepository(session)

    def resolveLogin(self, tokens: GoogleTokensDto, info: GoogleUserInfoDto, currentUser: User | None) -> User:
        """Find or create the user, then attach (or refresh) the Gmail account.

        - Signed out: sign in the user who owns this email, or create one.
        - Signed in (connect flow): attach this inbox to the current user.
        """
        gmail = self._requireProvider(ProviderKey.GMAIL)
        user = currentUser or self._findOrCreateUser(gmail, info)

        owner = self.accounts.findByIdentifier(gmail, info.email)
        if owner is not None and owner.user_id != user.id:
            raise ConflictError(f"{info.email} is already linked to another Recall account")

        account = self.accounts.findForUser(user.id, gmail, info.email)
        stored = account.getCredentials() if account else None
        credentials = OAuthCredentials.fromTokens(
            accessToken=tokens.access_token,
            expiresInSeconds=tokens.expires_in,
            # Google only returns a refresh token on first consent; keep ours otherwise.
            refreshToken=tokens.refresh_token or (stored.refresh_token if stored else None),
        )

        if account is None:
            account = ConnectedAccount(
                user_id=user.id,
                provider_id=gmail.id,
                account_identifier=info.email,
                display_label=info.email,
                is_active=True,
            )
            self.accounts.add(account)
        account.setCredentials(credentials)

        self.session.commit()
        return user

    def _findOrCreateUser(self, gmail: Provider, info: GoogleUserInfoDto) -> User:
        user = self.users.findByEmail(info.email)
        if user is not None:
            return user

        # This inbox may already be connected as a secondary account: sign into its owner.
        existing = self.accounts.findByIdentifier(gmail, info.email)
        if existing is not None:
            owner = self.users.findById(existing.user_id)
            if owner is not None:
                return owner

        freePlan = self.plans.findByName(FREE_PLAN_NAME)
        if freePlan is None:
            raise RuntimeError(f"Plan '{FREE_PLAN_NAME}' is missing; run scripts/seed_providers.py")
        user = User(
            name=info.name,
            primary_email=info.email,
            profile_picture_url=info.picture,
            plan_id=freePlan.id,
        )
        return self.users.add(user)

    def _requireProvider(self, key: ProviderKey) -> Provider:
        provider = self.providers.findByKey(key)
        if provider is None:
            raise RuntimeError(f"Provider '{key.value}' is missing; run scripts/seed_providers.py")
        return provider
