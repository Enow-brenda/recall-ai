from pydantic import BaseModel


class GoogleTokensDto(BaseModel):
    """Token response from Google's token endpoint."""

    access_token: str
    expires_in: int
    refresh_token: str | None = None


class GoogleUserInfoDto(BaseModel):
    """Who signed in, from Google's userinfo endpoint."""

    email: str
    name: str | None = None
    picture: str | None = None
