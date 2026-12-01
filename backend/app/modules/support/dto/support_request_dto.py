from pydantic import BaseModel

DEFAULT_CATEGORY = "General"


class SupportRequestDto(BaseModel):
    name: str = ""
    email: str = ""
    category: str = ""
    message: str

    def categoryOrDefault(self) -> str:
        return self.category or DEFAULT_CATEGORY
