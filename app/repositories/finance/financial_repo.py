from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.finance.finance_model import FinancialLineRecord, InvoiceRecord


class FinancialRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def lines(self, statement: str, year: int | None = None) -> list[FinancialLineRecord]:
        query = select(FinancialLineRecord).where(FinancialLineRecord.statement == statement)
        if year is not None:
            query = query.where(FinancialLineRecord.year == year)
        result = await self.session.scalars(
            query.order_by(FinancialLineRecord.year, FinancialLineRecord.sort_order)
        )
        return list(result.all())


class InvoiceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def outstanding(self) -> list[InvoiceRecord]:
        result = await self.session.scalars(
            select(InvoiceRecord).where(InvoiceRecord.paid.is_(False)).order_by(InvoiceRecord.customer, InvoiceRecord.due_date)
        )
        return list(result.all())
