from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class PaginationDto(BaseModel):
    page: int
    page_size: int
    total_items: int
    total_pages: int


class ApiResponseDto(BaseModel, Generic[T]):
    """Envelope every endpoint returns."""

    success: bool
    status_code: int
    message: str = ""
    data: T | None = None
    errors: str | None = None
    pagination: PaginationDto | None = None

    @classmethod
    def ok(cls, data=None, message: str = "Success", status: int = 200) -> "ApiResponseDto":
        return cls(success=True, status_code=status, message=message, data=data)

    @classmethod
    def fail(cls, status: int, message: str, errors: str | None = None) -> "ApiResponseDto":
        return cls(success=False, status_code=status, message=message, errors=errors)
