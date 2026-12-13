"""Configuration read from the environment / .env file."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
# Real environment variables win over .env (so Docker / CI can override it).
load_dotenv(BASE_DIR / ".env")


def _env(name: str) -> str | None:
    value = (os.getenv(name) or "").strip()
    return value or None


def _database_url() -> str:
    """PostgreSQL only. Accepts postgresql:// or postgres:// and uses the async psycopg 3 driver."""
    url = _env("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set. Point it at PostgreSQL (see .env.example).")
    for prefix in ("postgresql://", "postgres://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    if url.startswith("postgresql+psycopg://"):
        return url
    raise RuntimeError("DATABASE_URL must be a PostgreSQL URL: postgresql://USER:PASSWORD@HOST:PORT/DB")


DATABASE_URL = _database_url()

JWT_SECRET = _env("JWT_SECRET")
if not JWT_SECRET:
    raise RuntimeError("JWT_SECRET is not set (see .env.example)")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "60"))

SEED_PASSWORD = _env("SEED_PASSWORD") or "Demo@12345"
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:4300").split(",")
