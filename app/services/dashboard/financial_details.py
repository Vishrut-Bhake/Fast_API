from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exception import NotFoundError
from app.repositories.finance.financial_repo import FinancialRepository
from app.repositories.finance.sales_repo import SalesRepository
from app.schemas.dashboard.page_schema import FinancialDetailsPage
from app.services.dashboard.helpers import (
    MONTHS,
    breakdown,
    by_quarter_series,
    category_chart,
    drill,
    pct_change,
    point,
    row,
    table,
)

VIEWS = {"actuals", "vs_last_year", "pct_to_revenue"}


async def _quarter_table(sales: SalesRepository, fin: FinancialRepository, year: int):
    """{row label: [Q1, Q2, Q3, Q4]} for revenue by channel and cost-of-sales lines."""
    channels = await sales.distinct("channel")
    by_quarter = {}
    for r in await sales.aggregate(["channel", "quarter"], year=year):
        by_quarter.setdefault(r["channel"], {})[r["quarter"]] = r["sales"]
    revenue = {ch: [by_quarter.get(ch, {}).get(q, 0.0) for q in range(1, 5)] for ch in channels}
    quarter_totals = [sum(revenue[ch][q] for ch in channels) for q in range(4)]
    year_total = sum(quarter_totals)
    cos = {}
    for line in await fin.lines("income", year):
        if line.kind == "cos" and year_total:
            # Cost lines are annual: spread them by each quarter's share of revenue.
            cos[line.item] = [line.amount * quarter_totals[q] / year_total for q in range(4)]
    return revenue, cos, quarter_totals


async def build(session: AsyncSession, year: int, view: str) -> FinancialDetailsPage:
    if view not in VIEWS:
        raise NotFoundError(f"Unknown view '{view}'. Use one of: {', '.join(sorted(VIEWS))}")
    sales, fin = SalesRepository(session), FinancialRepository(session)
    years = await sales.years()
    channels = await sales.distinct("channel")
    product_groups = await sales.distinct("product_group")

    monthly = {r["month"]: r["sales"] for r in await sales.aggregate(["month"], year=year)}
    prev_monthly = {r["month"]: r["sales"] for r in await sales.aggregate(["month"], year=year - 1)}
    diff = {m: monthly.get(m, 0) - prev_monthly.get(m, 0) for m in range(1, 13)}
    pct = {m: pct_change(monthly.get(m, 0), prev_monthly.get(m, 0)) for m in range(1, 13)}

    channel_group = await sales.aggregate(["channel", "product_group"], year=year)
    sales_by_channel = breakdown(
        "Sales by channel",
        [point(ch, sum(r["sales"] for r in channel_group if r["channel"] == ch), f"ch-{ch}") for ch in channels],
        [
            drill(f"ch-{ch}", f"{ch} by product group",
                  [point(r["product_group"], r["sales"]) for r in channel_group if r["channel"] == ch])
            for ch in channels
        ],
    )

    products = await sales.aggregate(["product_group", "product"], year=year)
    sales_by_group = breakdown(
        "Sales by product group",
        [point(g, sum(r["sales"] for r in products if r["product_group"] == g), f"pg-{g}") for g in product_groups],
        [
            drill(f"pg-{g}", f"{g}",
                  sorted((point(r["product"], r["sales"]) for r in products if r["product_group"] == g),
                         key=lambda p: -p.y))
            for g in product_groups
        ],
    )

    cities = await sales.aggregate(["territory", "city"], year=year)
    territories = sorted({r["territory"] for r in cities})
    sales_by_territory = breakdown(
        "Sales by territory",
        sorted(
            (point(t, sum(r["sales"] for r in cities if r["territory"] == t), f"t-{t}") for t in territories),
            key=lambda p: -p.y,
        ),
        [
            drill(f"t-{t}", f"{t}: cities",
                  sorted((point(r["city"], r["sales"]) for r in cities if r["territory"] == t), key=lambda p: -p.y))
            for t in territories
        ],
    )

    # Summary table (revenue by channel + cost of sales), by quarter
    revenue, cos, quarter_totals = await _quarter_table(sales, fin, year)
    prev_revenue, prev_cos, _ = await _quarter_table(sales, fin, year - 1)

    def cells(values: list[float], previous: list[float]) -> list[float | None]:
        if view == "actuals":
            shown = values
        elif view == "vs_last_year":
            shown = [v - p for v, p in zip(values, previous)]
        else:
            shown = [v / quarter_totals[i] * 100 if quarter_totals[i] else None for i, v in enumerate(values)]
        total = None if view == "pct_to_revenue" and not sum(quarter_totals) else (
            sum(values) / sum(quarter_totals) * 100 if view == "pct_to_revenue" else sum(shown)
        )
        return [*shown, total]

    zeros = [0.0] * 4
    rows = [row("Revenues", [None] * 5, level=0, bold=True)]
    rows += [row(ch, cells(revenue[ch], prev_revenue.get(ch, zeros))) for ch in channels]
    total_revenue = [sum(revenue[ch][q] for ch in channels) for q in range(4)]
    prev_total = [sum(prev_revenue[ch][q] for ch in channels) for q in range(4)]
    rows.append(row("Total Revenues", cells(total_revenue, prev_total), level=1, bold=True))
    rows.append(row("Cost of Sales", [None] * 5, level=0, bold=True))
    rows += [row(item, cells(values, prev_cos.get(item, zeros))) for item, values in cos.items()]

    return FinancialDetailsPage(
        year=year,
        years=years,
        view=view,
        sales_by_month_and_quarter=category_chart(MONTHS, by_quarter_series({m: monthly.get(m, 0) for m in range(1, 13)})),
        sales_by_channel=sales_by_channel,
        sales_by_product_group=sales_by_group,
        sales_by_territory=sales_by_territory,
        this_year_vs_last_year=category_chart(MONTHS, by_quarter_series(diff)),
        percent_change_vs_last_year=category_chart(MONTHS, by_quarter_series(pct)),
        summary=table(["Q1", "Q2", "Q3", "Q4", "Annual Totals"], rows),
    )
