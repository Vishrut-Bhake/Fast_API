from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exception import NotFoundError
from app.repositories.finance.financial_repo import InvoiceRepository
from app.repositories.finance.sales_repo import SalesRepository
from app.schemas.dashboard.page_schema import (
    CustomerAging,
    InvoiceRow,
    TrialBalancePage,
    UpcomingInvoice,
)
from app.services.dashboard.helpers import breakdown, drill, kpi, point, r2, row, table

BUCKETS = ["Not yet due", "Age 1-30 Days", "Age 31-60 Days", "Age 61-90 Days", "Age 90+ Days"]


def bucket_for(days_past_due: int) -> str:
    if days_past_due <= 0:
        return BUCKETS[0]
    if days_past_due <= 30:
        return BUCKETS[1]
    if days_past_due <= 60:
        return BUCKETS[2]
    if days_past_due <= 90:
        return BUCKETS[3]
    return BUCKETS[4]


async def build(session: AsyncSession, as_of: date | None, customer: str | None) -> TrialBalancePage:
    if as_of is None:
        data_range = await SalesRepository(session).date_range()
        if data_range is None:
            raise NotFoundError("No data loaded. Run `alembic upgrade head`.")
        as_of = data_range[1]  # age invoices as of the last day we have sales for
    invoices = await InvoiceRepository(session).outstanding()
    customer_names = sorted({i.customer for i in invoices})
    if customer:
        invoices = [i for i in invoices if i.customer == customer]

    enriched = []
    for inv in invoices:
        days = (as_of - inv.due_date).days
        enriched.append((inv, days, bucket_for(days)))

    by_bucket = {b: 0.0 for b in BUCKETS}
    by_bucket_customer: dict[str, dict[str, float]] = {b: {} for b in BUCKETS}
    customers: dict[str, list] = {}
    for inv, days, bucket in enriched:
        by_bucket[bucket] += inv.amount
        by_bucket_customer[bucket][inv.customer] = by_bucket_customer[bucket].get(inv.customer, 0) + inv.amount
        customers.setdefault(inv.customer, []).append((inv, days, bucket))

    # Aging chart: bucket -> top customers -> that customer's invoices in the bucket
    drills = []
    for bucket in BUCKETS:
        top = sorted(by_bucket_customer[bucket].items(), key=lambda kv: -kv[1])[:10]
        drills.append(drill(f"b-{bucket}", f"{bucket}: top customers",
                            [point(c, amt, f"bc-{bucket}-{c}") for c, amt in top]))
        for c, _ in top:
            drills.append(drill(f"bc-{bucket}-{c}", f"{c} ({bucket})",
                                [point(i.invoice_number, i.amount) for i, _, b in customers[c] if b == bucket]))
    aging_chart = breakdown("Receivables", [point(b, by_bucket[b], f"b-{b}") for b in BUCKETS], drills)

    aging_rows = [row(b, [by_bucket[b]], level=2) for b in BUCKETS]
    aging_rows.append(row("Total", [sum(by_bucket.values())], level=1, bold=True))

    customer_rows = []
    for name in sorted(customers):
        items = customers[name]
        customer_rows.append(
            CustomerAging(
                customer=name,
                total=r2(sum(i.amount for i, _, _ in items)),
                buckets={b: r2(sum(i.amount for i, _, bk in items if bk == b)) for b in BUCKETS},
                invoices=[
                    InvoiceRow(invoice_number=i.invoice_number, due_date=i.due_date, amount=r2(i.amount),
                               bucket=bk, days_past_due=d)
                    for i, d, bk in items
                ],
            )
        )

    upcoming = sorted((e for e in enriched if e[1] <= 0), key=lambda e: e[1])  # most days left first
    upcoming_rows = [
        UpcomingInvoice(customer=i.customer, invoice_number=i.invoice_number, due_date=i.due_date,
                        days_left=-d, amount=r2(i.amount))
        for i, d, _ in upcoming[:25]
    ]
    return TrialBalancePage(
        as_of=as_of,
        kpis=[kpi("Outstanding Invoices", len(enriched)), kpi("Invoices Value", sum(e[0].amount for e in enriched), "currency")],
        customer_names=customer_names,
        aging_summary=table(["Receivables per group"], aging_rows),
        aging_chart=aging_chart,
        customers=customer_rows,
        upcoming=upcoming_rows,
    )
