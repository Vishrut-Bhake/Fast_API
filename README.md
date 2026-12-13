# Fast_API

FastAPI backend for a financial dashboard, built with SQLAlchemy, PostgreSQL, Alembic,
JWT authentication, and role-based authorization.

## Requirements

- Python 3.11+
- PostgreSQL

## Setup

Create and activate a virtual environment, then install the dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

Copy `.env.example` to `.env` and set `DATABASE_URL` to a PostgreSQL database and
`JWT_SECRET` to a long, randomly generated secret. For example:

```bash
cp .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

Put the generated value in `JWT_SECRET` in `.env`. Set `CORS_ORIGINS` to a
comma-separated list of trusted frontend origins if they differ from the default.

Create the database before applying migrations:

```bash
alembic upgrade head
```

The migrations create the schema, load the CSV data from `data/`, and create
demo accounts if the users table is empty. The default demo password is
`Demo@12345`; configure `SEED_PASSWORD` before migrating. Remove demo users and
change development credentials before using the service with real users.

## Run

```bash
uvicorn app.main:app --reload --port 8100
```

Interactive API documentation is available at [http://127.0.0.1:8100/docs](http://127.0.0.1:8100/docs).

## API areas

- `/auth`: sign-up, login, and the current user's profile
- `/users`: user administration
- `/dashboard`: financial dashboard data

Protected endpoints require a bearer token returned by `/auth/login`. Access
is authorized using the user's current database role.

## Database migrations

```bash
alembic upgrade head
alembic current
alembic revision --autogenerate -m "describe the schema change"
alembic downgrade -1
```

The application schema is managed by Alembic; it is not created automatically
at application startup.

## Tests

Set `DATABASE_URL` (or `TEST_DATABASE_URL`) in `.env` to a PostgreSQL database
that the test user can create and drop databases on. The test suite creates a
separate database by appending `_test` to the configured database name and
drops that test database when the suite finishes. **Do not point this at a
production database or use a production database name ending in `_test`.**

```bash
python -m pytest
```
