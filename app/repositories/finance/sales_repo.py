from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.finance.finance_model import SaleRecord

GROUPABLE = {
    "year", "quarter", "month", "date", "city", "territory",
    "channel", "product", "product_group", "customer",
}


class SalesRepository:
    """Read-only queries over the sales table. Aggregation happens in SQL."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    @staticmethod
    def _filters(
        year: int | None,
        start: date | None,
        end: date | None,
        territories: list[str] | None,
        channels: list[str] | None,
        product_groups: list[str] | None,
        equals: dict[str, object],
    ) -> list:
        conditions = []
        if year is not None:
            conditions.append(SaleRecord.year == year)
        if start is not None:
            conditions.append(SaleRecord.date >= start)
        if end is not None:
            conditions.append(SaleRecord.date <= end)
        if territories:
            conditions.append(SaleRecord.territory.in_(territories))
        if channels:
            conditions.append(SaleRecord.channel.in_(channels))
        if product_groups:
            conditions.append(SaleRecord.product_group.in_(product_groups))
        for column, value in equals.items():
            if column not in GROUPABLE:
                raise ValueError(f"Cannot filter on {column}")
            conditions.append(getattr(SaleRecord, column) == value)
        return conditions

    async def aggregate(
        self,
        group_by: list[str],
        *,
        year: int | None = None,
        start: date | None = None,
        end: date | None = None,
        territories: list[str] | None = None,
        channels: list[str] | None = None,
        product_groups: list[str] | None = None,
        **equals: object,
    ) -> list[dict]:
        """SUM(sales), SUM(profit) and COUNT(*) grouped by the given columns."""
        columns = [getattr(SaleRecord, name) for name in group_by if name in GROUPABLE]
        query = select(
            *columns,
            func.sum(SaleRecord.total_sales).label("sales"),
            func.sum(SaleRecord.total_profit).label("profit"),
            func.count().label("count"),
        ).where(*self._filters(year, start, end, territories, channels, product_groups, equals))
        if columns:
            query = query.group_by(*columns).order_by(*columns)
        result = await self.session.execute(query)
        return [dict(row) for row in result.mappings().all()]

    async def transactions(
        self,
        *,
        start: date | None,
        end: date | None,
        territories: list[str] | None,
        channels: list[str] | None,
        product_groups: list[str] | None,
        limit: int,
    ) -> tuple[list[SaleRecord], int]:
        conditions = self._filters(None, start, end, territories, channels, product_groups, {})
        total = await self.session.scalar(select(func.count()).select_from(SaleRecord).where(*conditions))
        rows = await self.session.scalars(
            select(SaleRecord).where(*conditions).order_by(SaleRecord.date, SaleRecord.id).limit(limit)
        )
        return list(rows), total or 0

    async def distinct(self, column: str) -> list[str]:
        if column not in GROUPABLE:
            raise ValueError(column)
        col = getattr(SaleRecord, column)
        return list((await self.session.scalars(select(col).distinct().order_by(col))).all())

    async def years(self) -> list[int]:
        return [int(y) for y in await self.distinct("year")]

    async def date_range(self) -> tuple[date, date] | None:
        """First and last sale date, or None while the table is empty."""
        row = (await self.session.execute(select(func.min(SaleRecord.date), func.max(SaleRecord.date)))).one()
        return (row[0], row[1]) if row[0] else None
