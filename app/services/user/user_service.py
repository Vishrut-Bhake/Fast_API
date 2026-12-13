from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exception.auth_errors import CannotChangeOwnRoleError, UserNotFoundError
from app.models.user.user_model import Role, UserRecord


class UserService:
    """User administration (admins only; the routes enforce that)."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_users(self) -> list[UserRecord]:
        result = await self.session.scalars(select(UserRecord).order_by(UserRecord.created_at, UserRecord.email))
        return list(result.all())

    async def set_role(self, user_id: UUID, role: Role, acting_admin: UserRecord) -> UserRecord:
        if user_id == acting_admin.id:
            raise CannotChangeOwnRoleError()  # avoids locking the last admin out
        user = await self.session.get(UserRecord, user_id)
        if user is None:
            raise UserNotFoundError(str(user_id))
        user.role = role
        await self.session.commit()
        return user
