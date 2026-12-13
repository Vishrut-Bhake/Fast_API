from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exception.auth_errors import (
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
)
from app.core.password import DUMMY_HASH, hash_password, verify_password
from app.core.security import create_access_token
from app.core.settings import JWT_EXPIRE_MINUTES
from app.models.user.user_model import Role, UserRecord
from app.schemas.auth.auth_schema import LoginRequest, SignupRequest, TokenResponse


def _token_for(user_id: UUID) -> TokenResponse:
    return TokenResponse(access_token=create_access_token(user_id), expires_in=JWT_EXPIRE_MINUTES * 60)


class AuthService:
    """Sign-up and login. Issues a JWT whose `sub` is the user's UUID."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def _find_by_email(self, email: str) -> UserRecord | None:
        return await self.session.scalar(select(UserRecord).where(UserRecord.email == email.lower()))

    async def signup(self, data: SignupRequest) -> TokenResponse:
        email = str(data.email).lower()
        if await self._find_by_email(email) is not None:
            raise EmailAlreadyRegisteredError() from None
        user = UserRecord(
            email=email,
            name=data.name,
            password_hash=await hash_password(data.password),
            role=Role.viewer,  # everyone starts as a viewer; an admin can promote them
        )
        self.session.add(user)
        try:
            await self.session.commit()
        except IntegrityError:  # same email registered at the same moment
            await self.session.rollback()
            raise EmailAlreadyRegisteredError() from None
        return _token_for(user.id)

    async def login(self, data: LoginRequest) -> TokenResponse:
        user = await self._find_by_email(str(data.email))
        ok = await verify_password(data.password, user.password_hash if user else DUMMY_HASH)
        if user is None or not ok or not user.is_active:
            raise InvalidCredentialsError()
        return _token_for(user.id)
