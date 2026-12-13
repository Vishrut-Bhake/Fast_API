from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .errors import AppError


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, error: AppError) -> JSONResponse:
        # Same body shape FastAPI uses for HTTPException: {"detail": "..."}
        return JSONResponse(
            status_code=error.status_code,
            content={"detail": error.detail},
            headers=error.headers,
        )
