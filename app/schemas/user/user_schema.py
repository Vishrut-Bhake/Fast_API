from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.user.user_model import Role


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    name: str
    role: Role
    is_active: bool
    created_at: datetime


class RoleUpdate(BaseModel):
    role: Role
