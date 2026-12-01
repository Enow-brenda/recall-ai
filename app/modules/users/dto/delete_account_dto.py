from pydantic import BaseModel

DELETE_CONFIRMATION = "DELETE"


class DeleteAccountDto(BaseModel):
    """The user must type DELETE_CONFIRMATION to delete their account."""

    confirm: str

    def isConfirmed(self) -> bool:
        return self.confirm == DELETE_CONFIRMATION
