from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.finance.financial_repo import FinancialRepository
from app.repositories.finance.sales_repo import SalesRepository
from app.schemas.dashboard.chart_schema import BreakdownChart
from app.schemas.dashboard.page_schema import ActivityCharts, CashFlowPage
from app.services.dashboard.helpers import (
    breakdown,
    drill,
    point,
    r2,
    row,
    table,
    waterfall,
)


async def build(session: AsyncSession, year: int) -> CashFlowPage:
    years = await SalesRepository(session).years()
    lines = await FinancialRepository(session).lines("cashflow")
    this_year = [line for line in lines if line.year == year]
    SECTIONS = list(dict.fromkeys(line.section for line in lines))  # in stored order

    def total(section: str | None, kind: str, y: int = year) -> float:
        return sum(line.amount for line in lines if line.year == y and line.kind == kind and (section is None or line.section == section))

    # Table: every year as a column
    rows = []
    for section in SECTIONS:
        rows.append(row(f"{section}", [None] * len(years), level=0, bold=True))
        for subgroup in ("Cash receipts from", "Cash paid for"):
            items = [line.item for line in lines if line.year == years[0] and line.section == section and line.subgroup == subgroup]
            rows.append(row(subgroup, [None] * len(years), level=1, bold=True))
            for item in items:
                rows.append(row(item, [next((line.amount for line in lines if line.year == y and line.item == item), 0) for y in years]))
        rows.append(row(f"Net Cash from {section}",
                        [total(section, "in", y) - total(section, "out", y) for y in years], level=1, bold=True))
    rows.append(row("Net Change in Cash",
                    [total(None, "in", y) - total(None, "out", y) for y in years], level=0, bold=True))

    def items_of(kind: str, section: str | None = None):
        return [(line.item, line.amount) for line in this_year if line.kind == kind and (section is None or line.section == section) and line.amount]

    category = breakdown(
        "Cash Flow Category",
        [point("Cash receipts", total(None, "in"), "cat-in"), point("Cash paid", total(None, "out"), "cat-out")],
        [
            drill("cat-in", "Cash receipts", [point(n, a) for n, a in items_of("in")]),
            drill("cat-out", "Cash paid", [point(n, a) for n, a in items_of("out")]),
        ],
    )

    def donut(name: str, kind: str, section: str) -> BreakdownChart:
        return breakdown(name, [point(n, a) for n, a in items_of(kind, section)])

    activities = [
        ActivityCharts(
            name=section,
            total_in=r2(total(section, "in")),
            total_out=r2(total(section, "out")),
            cash_in=donut("Cash in", "in", section),
            cash_out=donut("Cash out", "out", section),
        )
        for section in SECTIONS
    ]
    by_type = waterfall(
        "Cash Flow by Type",
        [(s, total(s, "in") - total(s, "out")) for s in SECTIONS],
        "Net change in cash",
    )
    return CashFlowPage(year=year, years=years, table=table([str(y) for y in years], rows),
                        category=category, by_type=by_type, activities=activities)
