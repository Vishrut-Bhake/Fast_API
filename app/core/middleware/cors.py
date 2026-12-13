from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.settings import CORS_ORIGINS


def register_cors(app: FastAPI) -> None:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Content-Type", "Authorization"],
    )
