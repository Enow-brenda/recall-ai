from datetime import datetime, timedelta, timezone

from pydantic import BaseModel

# Refresh the access token when it has less than this left.
REFRESH_MARGIN = timedelta(minutes=60)


class OAuthCredentials(BaseModel):
    """Tokens stored (as JSON) on a connected account."""

    access_token: str
    refresh_token: str | None = None
    expires_at: datetime

    @classmethod
    def fromTokens(cls, accessToken: str, expiresInSeconds: int, refreshToken: str | None) -> "OAuthCredentials":
        return cls(
            access_token=accessToken,
            refresh_token=refreshToken,
            expires_at=datetime.now(timezone.utc) + timedelta(seconds=expiresInSeconds),
        )

    def isFresh(self) -> bool:
        return self.expires_at - REFRESH_MARGIN > datetime.now(timezone.utc)

    def withNewAccessToken(self, accessToken: str, expiresInSeconds: int) -> "OAuthCredentials":
        return OAuthCredentials.fromTokens(accessToken, expiresInSeconds, self.refresh_token)
