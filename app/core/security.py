"""JWT helpers and the dependencies protected routes use.

get_current_user_id -> who is calling (the token's `sub`, a UUID)
get_current_user    -> the same, loaded from the database (so role changes apply at once)
require_role(role)  -> authorization: 403 unless the user's role is `role` or higher
"""
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_async_session
from app.core.exception.auth_errors import (
    InsufficientRoleError,
    InvalidTokenError,
    NotAuthenticatedError,
)
from app.core.settings import JWT_ALGORITHM, JWT_EXPIRE_MINUTES, JWT_SECRET
from app.models.user.user_model import ROLE_RANK, Role, UserRecord

# auto_error=False so a missing header gives our own 401 body, not FastAPI's 403.
bearer_scheme = HTTPBearer(auto_error=False)


def create_access_token(user_id: UUID) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=JWT_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> UUID:
    """Return the user id (the `sub` claim) or raise a 401 error."""
    try:
        payload = jwt.decode(
            token, JWT_SECRET, algorithms=[JWT_ALGORITHM], options={"require": ["exp", "sub"]}
        )
        return UUID(payload["sub"])
    except jwt.ExpiredSignatureError:
        raise InvalidTokenError("Token has expired") from None
    except (jwt.PyJWTError, ValueError):
        raise InvalidTokenError() from None


async def get_current_user_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> UUID:
    """Who is calling? Reads `Authorization: Bearer <jwt>` and returns the user's UUID."""
    if credentials is None:
        raise NotAuthenticatedError()
    return decode_access_token(credentials.credentials)


async def get_current_user(
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_async_session),
) -> UserRecord:
    user = await db.get(UserRecord, user_id)
    if user is None or not user.is_active:
        raise InvalidTokenError("Account no longer exists or is disabled")
    return user


def require_role(minimum: Role):
    """Dependency factory: `Depends(require_role(Role.analyst))`."""

    async def check(user: UserRecord = Depends(get_current_user)) -> UserRecord:
        if ROLE_RANK[user.role] < ROLE_RANK[minimum]:
            raise InsufficientRoleError(minimum.value)
        return user

    return check
