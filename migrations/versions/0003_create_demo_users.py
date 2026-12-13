"""create the three demo accounts (admin, analyst, viewer)

The password is SEED_PASSWORD from the environment (.env), never stored in code. Skipped if the
users table already has rows. Remove these accounts before using a database for real users.

Revision ID: 0003
Revises: 0002
"""
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

from app.core.password import hash_password_sync
from app.core.settings import SEED_PASSWORD

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DEMO_USERS = [
    ("admin@demo.com", "Demo Admin", "admin"),
    ("analyst@demo.com", "Demo Analyst", "analyst"),
    ("viewer@demo.com", "Demo Viewer", "viewer"),
]


def upgrade() -> None:
    bind = op.get_bind()
    if bind.scalar(sa.text("select count(*) from users")):
        return
    users = sa.table(
        "users",
        sa.column("id", sa.Uuid()), sa.column("email"), sa.column("name"), sa.column("password_hash"),
        sa.column("role"), sa.column("is_active"), sa.column("created_at", sa.DateTime(timezone=True)),
    )
    password_hash = hash_password_sync(SEED_PASSWORD)
    op.bulk_insert(users, [
        {"id": uuid.uuid4(), "email": email, "name": name, "password_hash": password_hash,
         "role": role, "is_active": True, "created_at": datetime.now(UTC)}
        for email, name, role in DEMO_USERS
    ])


def downgrade() -> None:
    emails = ", ".join(f"'{email}'" for email, _, _ in DEMO_USERS)
    op.execute(sa.text(f"delete from users where email in ({emails})"))
