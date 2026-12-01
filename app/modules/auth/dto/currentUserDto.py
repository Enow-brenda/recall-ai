import uuid

from pydantic import BaseModel

from app.modules.users.models.user import User


class CurrentUserDto(BaseModel):
    id: uuid.UUID
    email: str
    name: str | None

    @classmethod
    def fromModel(cls, user: User) -> "CurrentUserDto":
        return cls(id=user.id, email=user.primary_email, name=user.name)
