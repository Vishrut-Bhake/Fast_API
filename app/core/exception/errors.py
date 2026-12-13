"""Base errors. Services raise these; the handler turns them into HTTP responses."""
from typing import ClassVar


class AppError(Exception):
    status_code = 500
    default_detail = "Internal server error"
    headers: ClassVar[dict[str, str] | None] = None

    def __init__(self, detail: str | None = None) -> None:
        self.detail = detail or self.default_detail
        super().__init__(self.detail)


class NotFoundError(AppError):
    status_code = 404
    default_detail = "Not found"


class ConflictError(AppError):
    status_code = 400
    default_detail = "Already exists"


class UnauthorizedError(AppError):
    """Not logged in, or the token is missing / invalid / expired."""

    status_code = 401
    default_detail = "Not authenticated"
    headers: ClassVar[dict[str, str] | None] = {"WWW-Authenticate": "Bearer"}


class ForbiddenError(AppError):
    """Logged in, but your role does not allow this."""

    status_code = 403
    default_detail = "Not allowed"
