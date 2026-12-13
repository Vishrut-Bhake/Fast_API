from collections import defaultdict
from datetime import date, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exception import NotFoundError
from app.repositories.finance.sales_repo import SalesRepository
from app.schemas.dashboard.page_schema import (
    FilterOptions,
    RevenueInsightsPage,
    SalesOverTime,
    TransactionRow,
)
from app.services.dashboard.helpers import (
    MONTHS,
    breakdown,
    drill,
    kpi,
    point,
    r2,
    waterfall,
)


async def build(
    session: AsyncSession,
    start: date | None,
    end: date | None,
    territories: list[str] | None,
    channels: list[str] | None,
    product_groups: list[str] | None,
) -> RevenueInsightsPage:
    repo = SalesRepository(session)
    data_range = await repo.date_range()
    if data_range is None:
        raise NotFoundError("No data loaded. Run `alembic upgrade head`.")
    first_day, last_day = data_range
    # Default period: the last 12 months of data.
    end = end or last_day
    start = start or max(first_day, end - timedelta(days=364))
    filters = dict(start=start, end=end, territories=territories, channels=channels, product_groups=product_groups)

    daily = await repo.aggregate(["date"], **filters)
    total_sales = sum(d["sales"] for d in daily)
    total_profit = sum(d["profit"] for d in daily)

    # Monthly totals + the days inside each month (for drilldown)
    month_total: dict[tuple[int, int], float] = defaultdict(float)
    month_days: dict[tuple[int, int], list] = defaultdict(list)
    for d in daily:
        key = (d["date"].year, d["date"].month)
        month_total[key] += d["sales"]
        month_days[key].append(point(d["date"].isoformat(), d["sales"]))
    keys = sorted(month_total)
    totals = [r2(month_total[k]) for k in keys]
    previous_highest = [max(totals[:i], default=totals[i]) if i else totals[i] for i in range(len(totals))]
    rolling = [r2(sum(totals[max(0, i - 2): i + 1]) / len(totals[max(0, i - 2): i + 1])) for i in range(len(totals))]
    labels = [f"{MONTHS[m - 1]} {y}" for y, m in keys]
    over_time = SalesOverTime(
        categories=labels,
        total_sales=totals,
        previous_highest=[r2(v) for v in previous_highest],
        rolling_average=rolling,
        drilldown=[drill(f"days-{y}-{m}", f"{MONTHS[m - 1]} {y} by day", month_days[(y, m)]) for y, m in keys],
        point_drilldown=[f"days-{y}-{m}" for y, m in keys],
    )

    # Top 5 customers -> their top products
    by_customer_product = await repo.aggregate(["customer", "product"], **filters)
    per_customer: dict[str, float] = defaultdict(float)
    for r in by_customer_product:
        per_customer[r["customer"]] += r["sales"]
    top5 = sorted(per_customer.items(), key=lambda kv: -kv[1])[:5]
    top_customers = breakdown(
        "Top 5 Customers",
        [point(c, v, f"cust-{c}") for c, v in top5],
        [
            drill(f"cust-{c}", f"{c}: top products",
                  sorted((point(r["product"], r["sales"]) for r in by_customer_product if r["customer"] == c),
                         key=lambda p: -p.y)[:8])
            for c, _ in top5
        ],
    )

    rows, total_rows = await repo.transactions(
        start=start, end=end, territories=territories, channels=channels, product_groups=product_groups, limit=100
    )
    return RevenueInsightsPage(
        kpis=[
            kpi("Total Sales", total_sales, "currency"),
            kpi("Total Profits", total_profit, "currency"),
            kpi("Profit Margins", total_profit / total_sales * 100 if total_sales else 0, "percent"),
        ],
        filters=FilterOptions(
            territories=await repo.distinct("territory"),
            channels=await repo.distinct("channel"),
            product_groups=await repo.distinct("product_group"),
            min_date=first_day,
            max_date=last_day,
            start=start,
            end=end,
        ),
        sales_over_time=over_time,
        cumulative_by_month=waterfall("Total Sales by Month & Year", list(zip(labels, totals)), "Total"),
        top_customers=top_customers,
        transactions=[
            TransactionRow(
                date=t.date, city=t.city, territory=t.territory, product=t.product, customer=t.customer,
                total_sales=r2(t.total_sales), total_profit=r2(t.total_profit),
                profit_margin=r2(t.total_profit / t.total_sales * 100 if t.total_sales else 0),
            )
            for t in rows
        ],
        total_transactions=total_rows,
    )
