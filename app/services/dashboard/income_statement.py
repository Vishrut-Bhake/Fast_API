from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.finance.financial_repo import FinancialRepository
from app.repositories.finance.sales_repo import SalesRepository
from app.schemas.dashboard.page_schema import IncomeStatementPage
from app.services.dashboard.helpers import (
    MONTHS,
    QUARTERS,
    breakdown,
    category_chart,
    drill,
    kpi,
    months_in,
    pct_change,
    point,
    row,
    table,
    waterfall,
)


async def _totals(sales: SalesRepository, fin: FinancialRepository, year: int):
    """Revenue by channel, and cost lines, for one year (all zero when the year has no data)."""
    revenue = {r["channel"]: r["sales"] for r in await sales.aggregate(["channel"], year=year)}
    lines = await fin.lines("income", year)
    cos = {line.item: line.amount for line in lines if line.kind == "cos"}
    opex = {line.item: line.amount for line in lines if line.kind == "expense"}
    return revenue, cos, opex


async def build(session: AsyncSession, year: int) -> IncomeStatementPage:
    sales, fin = SalesRepository(session), FinancialRepository(session)
    channels = await sales.distinct("channel")
    years = await sales.years()

    revenue, cos, opex = await _totals(sales, fin, year)
    prev_revenue, prev_cos, prev_opex = await _totals(sales, fin, year - 1)
    total_revenue, total_cos, total_opex = sum(revenue.values()), sum(cos.values()), sum(opex.values())
    prev_total_revenue = sum(prev_revenue.values())
    prev_profit = prev_total_revenue - sum(prev_cos.values()) - sum(prev_opex.values())

    # Revenues by channel (donut) -> product group
    channel_groups = await sales.aggregate(["channel", "product_group"], year=year)
    revenue_by_channel = breakdown(
        "Revenue",
        [point(ch, revenue.get(ch, 0), f"channel-{ch}") for ch in channels],
        [
            drill(f"channel-{ch}", f"{ch} by product group",
                  [point(r["product_group"], r["sales"]) for r in channel_groups if r["channel"] == ch])
            for ch in channels
        ],
    )

    # Revenues vs expenses (pie) -> channels / cost groups -> lines
    revenue_vs_expenses = breakdown(
        "Revenues vs Expenses",
        [point("Revenues", total_revenue, "rv-revenue"), point("Expenses", total_cos + total_opex, "rv-expenses")],
        [
            drill("rv-revenue", "Revenues by channel", [point(ch, revenue.get(ch, 0)) for ch in channels]),
            drill("rv-expenses", "Expenses",
                  [point("Cost of Sales", total_cos, "rv-cos"), point("Operating Expenses", total_opex, "rv-opex")]),
            drill("rv-cos", "Cost of Sales", [point(k, v) for k, v in cos.items()]),
            drill("rv-opex", "Operating Expenses", [point(k, v) for k, v in opex.items()]),
        ],
    )

    # Monthly revenue by channel (used by two charts)
    month_channel = await sales.aggregate(["month", "channel"], year=year)
    by_month = {m: 0.0 for m in range(1, 13)}
    cell = {}
    for r in month_channel:
        by_month[r["month"]] += r["sales"]
        cell[(r["month"], r["channel"])] = r["sales"]

    revenue_by_month = breakdown(
        "Revenue by month",
        [point(MONTHS[m - 1], by_month[m], f"month-{m}") for m in range(1, 13)],
        [
            drill(f"month-{m}", f"{MONTHS[m - 1]} by channel",
                  [point(ch, cell.get((m, ch), 0)) for ch in channels])
            for m in range(1, 13)
        ],
    )

    # Quarter -> month -> channel
    quarter_drills = []
    for q in range(1, 5):
        quarter_drills.append(
            drill(f"q-{q}", f"{QUARTERS[q - 1]} by month",
                  [point(MONTHS[m - 1], by_month[m], f"qm-{m}") for m in months_in(q)])
        )
    for m in range(1, 13):
        quarter_drills.append(
            drill(f"qm-{m}", f"{MONTHS[m - 1]} by channel", [point(ch, cell.get((m, ch), 0)) for ch in channels])
        )
    revenue_by_quarter = breakdown(
        "Revenue by quarter",
        [point(QUARTERS[q - 1], sum(by_month[m] for m in months_in(q)), f"q-{q}") for q in range(1, 5)],
        quarter_drills,
    )

    stacked = category_chart(MONTHS, {ch: [cell.get((m, ch), 0) for m in range(1, 13)] for ch in channels})

    net_profit = total_revenue - total_cos - total_opex
    actuals_waterfall = waterfall(
        "Actuals by items",
        [("Total Revenues", total_revenue), ("Cost of Sales", -total_cos), ("Operating Expenses", -total_opex)],
        "Net Profit",
    )

    # Summary table: this year vs last year
    def comparison(label, actual, previous, level=2, bold=False):
        return row(label, [actual, previous, actual - previous, pct_change(actual, previous)], level, bold)

    rows = [row("Revenues", [None] * 4, level=0, bold=True)]
    rows += [comparison(ch, revenue.get(ch, 0), prev_revenue.get(ch, 0)) for ch in channels]
    rows.append(comparison("Total Revenues", total_revenue, prev_total_revenue, 1, True))
    rows.append(row("Cost of Sales", [None] * 4, level=0, bold=True))
    rows += [comparison(k, v, prev_cos.get(k, 0)) for k, v in cos.items()]
    rows.append(comparison("Total Cost of Sales", total_cos, sum(prev_cos.values()), 1, True))
    rows.append(comparison("Gross Profit", total_revenue - total_cos,
                           prev_total_revenue - sum(prev_cos.values()), 1, True))
    rows.append(row("Operating Expenses", [None] * 4, level=0, bold=True))
    rows += [comparison(k, v, prev_opex.get(k, 0)) for k, v in opex.items()]
    rows.append(comparison("Total Operating Expenses", total_opex, sum(prev_opex.values()), 1, True))
    rows.append(comparison("Net Profit", net_profit, prev_profit, 1, True))

    return IncomeStatementPage(
        year=year,
        years=years,
        kpis=[kpi("Selected Year Actual", total_revenue, "currency"), kpi("Selected Year Profit LY", prev_profit, "currency")],
        revenue_by_channel=revenue_by_channel,
        revenue_vs_expenses=revenue_vs_expenses,
        revenue_by_month=revenue_by_month,
        revenue_by_quarter=revenue_by_quarter,
        revenue_by_month_and_channel=stacked,
        actuals_waterfall=actuals_waterfall,
        summary=table(["Selected Year Actuals", "Previous Year Actuals", "TY vs PY Actuals", "TY vs PY %"], rows),
    )
