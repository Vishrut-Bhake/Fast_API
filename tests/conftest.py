import os
from datetime import UTC, datetime, timedelta
from pathlib import Path

import psycopg
from dotenv import dotenv_values
from sqlalchemy.engine import make_url

BE_DIR = Path(__file__).resolve().parents[1]


def _test_database_url():
    """The tests get their own PostgreSQL database, `<your database>_test`, on the same server.

    It is dropped and recreated for every test run. The real database is never touched.
    """
    base = os.getenv("TEST_DATABASE_URL") or os.getenv("DATABASE_URL") or dotenv_values(BE_DIR / ".env").get("DATABASE_URL")
    if not base:
        raise RuntimeError("Set DATABASE_URL in BE/.env (or TEST_DATABASE_URL) so the tests know which Postgres server to use.")
    url = make_url(base)
    name = url.database if url.database.endswith("_test") else f"{url.database}_test"
    return url.set(drivername="postgresql", database=name)


def _recreate_database(url, *, keep: bool) -> None:
    """Drop the test database; create it again when keep=True. Refuses any name not ending in _test."""
    assert url.database.endswith("_test"), "refusing to drop a database that is not a *_test database"
    with psycopg.connect(
        host=url.host, port=url.port, user=url.username, password=url.password, dbname="postgres", autocommit=True
    ) as conn:
        conn.execute(f'DROP DATABASE IF EXISTS "{url.database}" WITH (FORCE)')
        if keep:
            conn.execute(f'CREATE DATABASE "{url.database}"')


# Must run before the app is imported, so the app connects to the test database.
TEST_URL = _test_database_url()
_recreate_database(TEST_URL, keep=True)
os.environ["DATABASE_URL"] = TEST_URL.render_as_string(hide_password=False)
os.environ["JWT_SECRET"] = "test-secret-test-secret-test-secret-123"
os.environ["SEED_PASSWORD"] = "Demo@12345"

import jwt  # noqa: E402
import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.settings import JWT_ALGORITHM, JWT_SECRET  # noqa: E402
from app.main import app  # noqa: E402

PASSWORD = "Demo@12345"

@pytest.fixture(scope="session")
def client():
    """The schema, finance data and demo users come from the real Alembic migrations, run on the test database."""
    command.upgrade(Config(str(BE_DIR / "alembic.ini")), "head")
    with TestClient(app) as test_client:
        yield test_client
    _recreate_database(TEST_URL, keep=False)


def login(client, email: str, password: str = PASSWORD):
    return client.post("/auth/login", json={"email": email, "password": password})


def headers_for(client, role: str) -> dict[str, str]:
    token = login(client, f"{role}@demo.com").json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def viewer(client):
    return headers_for(client, "viewer")


@pytest.fixture(scope="session")
def analyst(client):
    return headers_for(client, "analyst")


@pytest.fixture(scope="session")
def admin(client):
    return headers_for(client, "admin")


def forged_token(sub: str, expires_in: timedelta = timedelta(hours=1), secret: str = JWT_SECRET) -> str:
    return jwt.encode(
        {"sub": sub, "exp": datetime.now(UTC) + expires_in}, secret, algorithm=JWT_ALGORITHM
    )
