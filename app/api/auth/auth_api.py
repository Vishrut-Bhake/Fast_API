from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_async_session
from app.core.security import get_current_user
from app.models.user.user_model import UserRecord
from app.schemas.auth.auth_schema import LoginRequest, SignupRequest, TokenResponse
from app.schemas.user.user_schema import UserResponse
from app.services.auth.auth_service import AuthService

router = APIRouter()


@router.post("/signup", status_code=201, response_model=TokenResponse)
async def signup(data: SignupRequest, db: AsyncSession = Depends(get_async_session)):
    """Create a viewer account and log in: returns a JWT like /auth/login does."""
    return await AuthService(db).signup(data)


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, db: AsyncSession = Depends(get_async_session)):
    return await AuthService(db).login(data)


@router.get("/me", response_model=UserResponse)
async def me(user: UserRecord = Depends(get_current_user)):
    """Who am I, and which role do I have? (The UI uses this to decide what to show.)"""
    return user
