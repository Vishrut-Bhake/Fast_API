from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_async_session
from app.core.security import require_role
from app.models.user.user_model import Role, UserRecord
from app.schemas.user.user_schema import RoleUpdate, UserResponse
from app.services.user.user_service import UserService

router = APIRouter()


@router.get("", response_model=list[UserResponse])
async def list_users(
    db: AsyncSession = Depends(get_async_session),
    _admin: UserRecord = Depends(require_role(Role.admin)),
):
    return await UserService(db).list_users()


@router.patch("/{user_id}/role", response_model=UserResponse)
async def change_role(
    user_id: UUID,
    body: RoleUpdate,
    db: AsyncSession = Depends(get_async_session),
    admin: UserRecord = Depends(require_role(Role.admin)),
):
    return await UserService(db).set_role(user_id, body.role, admin)
