"""load the finance data (sales, statement lines, invoices) from BE/data/*.csv

The data lives in the database, not in code. Tables that already hold rows are left alone.

Revision ID: 0002
Revises: 0001
"""
import csv
from collections.abc import Callable, Sequence
from datetime import date
from pathlib import Path

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DATA = Path(__file__).resolve().parents[2] / "data"
CHUNK = 1000

TABLES: dict[str, dict[str, Callable[[str], object]]] = {
    "sales": {
        "date": date.fromisoformat, "year": int, "quarter": int, "month": int,
        "city": str, "territory": str, "channel": str, "product": str, "product_group": str,
        "customer": str, "total_sales": float, "total_profit": float,
    },
    "financial_lines": {
        "statement": str, "year": int, "section": str, "subgroup": lambda v: v or None,
        "item": str, "kind": str, "amount": float, "sort_order": int,
    },
    "invoices": {
        "customer": str, "invoice_number": str, "due_date": date.fromisoformat,
        "amount": float, "paid": lambda v: v in ("t", "true", "True", "1"),
    },
}


def upgrade() -> None:
    bind = op.get_bind()
    for name, converters in TABLES.items():
        if bind.scalar(sa.text(f"select count(*) from {name}")):
            continue
        table = sa.table(name, *(sa.column(c) for c in converters))
        with (DATA / f"{name}.csv").open(newline="", encoding="utf-8") as f:
            rows = [{c: conv(raw[c]) for c, conv in converters.items()} for raw in csv.DictReader(f)]
        for i in range(0, len(rows), CHUNK):
            op.bulk_insert(table, rows[i : i + CHUNK])


def downgrade() -> None:
    for name in TABLES:
        op.execute(sa.text(f"delete from {name}"))
