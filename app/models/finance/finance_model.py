"""Tables behind the dashboards (the data the Power BI report was built on)."""
from datetime import date

from sqlalchemy import Boolean, Date, Float, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class SaleRecord(Base):
    """One sales transaction."""

    __tablename__ = "sales"
    __table_args__ = (Index("ix_sales_year_month", "year", "month"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    date: Mapped[date] = mapped_column(Date, index=True)
    year: Mapped[int] = mapped_column(Integer)
    quarter: Mapped[int] = mapped_column(Integer)
    month: Mapped[int] = mapped_column(Integer)
    city: Mapped[str] = mapped_column(String(60))
    territory: Mapped[str] = mapped_column(String(60), index=True)
    channel: Mapped[str] = mapped_column(String(30), index=True)
    product: Mapped[str] = mapped_column(String(40))
    product_group: Mapped[str] = mapped_column(String(30), index=True)
    customer: Mapped[str] = mapped_column(String(80), index=True)
    total_sales: Mapped[float] = mapped_column(Float)
    total_profit: Mapped[float] = mapped_column(Float)


class FinancialLineRecord(Base):
    """One line of the income statement, balance sheet or cash flow statement, per year."""

    __tablename__ = "financial_lines"
    __table_args__ = (Index("ix_lines_statement_year", "statement", "year"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    statement: Mapped[str] = mapped_column(String(20))  # income | balance | cashflow
    year: Mapped[int] = mapped_column(Integer)
    section: Mapped[str] = mapped_column(String(60))  # e.g. Current Assets, Operations
    subgroup: Mapped[str | None] = mapped_column(String(60), nullable=True)  # e.g. Cash paid for
    item: Mapped[str] = mapped_column(String(80))
    kind: Mapped[str] = mapped_column(String(20))  # cos|expense|asset|liability|equity|in|out
    amount: Mapped[float] = mapped_column(Float)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class InvoiceRecord(Base):
    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    customer: Mapped[str] = mapped_column(String(80), index=True)
    invoice_number: Mapped[str] = mapped_column(String(20), unique=True)
    due_date: Mapped[date] = mapped_column(Date)
    amount: Mapped[float] = mapped_column(Float)
    paid: Mapped[bool] = mapped_column(Boolean, default=False)
