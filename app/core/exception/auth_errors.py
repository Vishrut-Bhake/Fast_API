from app.core.exception import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
)


class NotAuthenticatedError(UnauthorizedError):
    def __init__(self) -> None:
        super().__init__("Not authenticated")


class InvalidTokenError(UnauthorizedError):
    def __init__(self, detail: str = "Invalid token") -> None:
        super().__init__(detail)


class InvalidCredentialsError(UnauthorizedError):
    def __init__(self) -> None:
        super().__init__("Incorrect email or password")


class EmailAlreadyRegisteredError(ConflictError):
    def __init__(self) -> None:
        super().__init__("An account with this email already exists")


class InsufficientRoleError(ForbiddenError):
    def __init__(self, needed: str) -> None:
        super().__init__(f"This needs the '{needed}' role or higher")


class UserNotFoundError(NotFoundError):
    def __init__(self, user_id: str) -> None:
        super().__init__(f"User not found with id {user_id}")


class CannotChangeOwnRoleError(ForbiddenError):
    def __init__(self) -> None:
        super().__init__("You cannot change your own role")
