from pydantic import BaseModel, Field, field_validator

HTTPS_PREFIX = "https://"


class PushKeysDto(BaseModel):
    p256dh: str = Field(min_length=1, max_length=255)
    auth: str = Field(min_length=1, max_length=255)


class PushSubscribeDto(BaseModel):
    """The browser's PushSubscription.toJSON()."""

    endpoint: str = Field(max_length=2000)
    keys: PushKeysDto

    @field_validator("endpoint")
    @classmethod
    def httpsOnly(cls, value: str) -> str:
        if not value.startswith(HTTPS_PREFIX):
            raise ValueError("Push endpoints are https addresses")
        return value


class PushUnsubscribeDto(BaseModel):
    endpoint: str = Field(max_length=2000)


class PushStatusDto(BaseModel):
    available: bool  # the server has VAPID keys
    public_key: str | None = None  # for PushManager.subscribe(applicationServerKey)
    devices: int = 0  # this user's subscribed browsers and apps
