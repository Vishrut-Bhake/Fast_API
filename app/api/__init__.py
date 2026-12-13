from fastapi import APIRouter

from app.api.auth.auth_api import router as auth_router
from app.api.dashboard.dashboard_api import router as dashboard_router
from app.api.user.user_api import router as user_router

api_router = APIRouter()

# /auth is public; every other router checks the JWT (and the role) on each route.
for router, prefix, tag in (
    (auth_router, "auth", "auth"),
    (user_router, "users", "users"),
    (dashboard_router, "dashboard", "dashboard"),
):
    api_router.include_router(router, prefix=f"/{prefix}", tags=[tag])
