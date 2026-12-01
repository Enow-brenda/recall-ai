import enum

from pydantic import BaseModel, ValidationError


class OAuthMode(str, enum.Enum):
    LOGIN = "login"      # sign in (or sign up)
    CONNECT = "connect"  # a signed-in user adds another inbox


class OAuthIntentDto(BaseModel):
    """Why the Google round trip was started; kept in a short-lived cookie."""

    mode: OAuthMode = OAuthMode.LOGIN
    provider_key: str | None = None

    def toCookie(self) -> str:
        return self.model_dump_json()

    @classmethod
    def fromCookie(cls, raw: str | None) -> "OAuthIntentDto":
        if not raw:
            return cls()
        try:
            return cls.model_validate_json(raw)
        except ValidationError:
            return cls()
