from urllib.parse import urlencode

import httpx

from app.core.config import settings
from app.modules.auth.constants import GOOGLE_AUTH_URL, GOOGLE_SCOPES, GOOGLE_TOKEN_URL, GOOGLE_USERINFO_URL
from app.modules.auth.dto.google_dto import GoogleTokensDto, GoogleUserInfoDto

GRANT_AUTHORIZATION_CODE = "authorization_code"
GRANT_REFRESH_TOKEN = "refresh_token"


class GoogleOAuthService:
    """Talks to Google's OAuth endpoints."""

    def buildAuthUrl(self, state: str, forceConsent: bool = False) -> str:
        params = {
            "client_id": settings.google_client_id,
            "redirect_uri": settings.oauthRedirectUri(),
            "response_type": "code",
            "scope": " ".join(GOOGLE_SCOPES),
            "access_type": "offline",
            "include_granted_scopes": "true",
            "state": state,  # CSRF protection, checked on callback
        }
        if forceConsent:
            # Google only returns a refresh_token on first consent; forcing the
            # consent screen guarantees a fresh one when (re)connecting.
            params["prompt"] = "consent"
        return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"

    def exchangeCode(self, code: str) -> GoogleTokensDto:
        response = httpx.post(
            GOOGLE_TOKEN_URL,
            data={
                "code": code,
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "redirect_uri": settings.oauthRedirectUri(),
                "grant_type": GRANT_AUTHORIZATION_CODE,
            },
        )
        response.raise_for_status()
        return GoogleTokensDto.model_validate(response.json())

    def refreshAccessToken(self, refreshToken: str) -> GoogleTokensDto:
        response = httpx.post(
            GOOGLE_TOKEN_URL,
            data={
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "refresh_token": refreshToken,
                "grant_type": GRANT_REFRESH_TOKEN,
            },
        )
        response.raise_for_status()
        return GoogleTokensDto.model_validate(response.json())

    def fetchUserInfo(self, accessToken: str) -> GoogleUserInfoDto:
        response = httpx.get(GOOGLE_USERINFO_URL, headers={"Authorization": f"Bearer {accessToken}"})
        response.raise_for_status()
        return GoogleUserInfoDto.model_validate(response.json())
