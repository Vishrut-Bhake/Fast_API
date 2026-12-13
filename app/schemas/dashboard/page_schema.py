from datetime import date

from pydantic import BaseModel

from app.schemas.dashboard.chart_schema import (
    BreakdownChart,
    CategoryChart,
    DrilldownSeries,
    Kpi,
    Table,
    WaterfallChart,
)


class IncomeStatementPage(BaseModel):
    year: int
    years: list[int]
    kpis: list[Kpi]
    revenue_by_channel: BreakdownChart
    revenue_vs_expenses: BreakdownChart
    revenue_by_month: BreakdownChart
    revenue_by_quarter: BreakdownChart
    revenue_by_month_and_channel: CategoryChart
    actuals_waterfall: WaterfallChart
    summary: Table


class FinancialDetailsPage(BaseModel):
    year: int
    years: list[int]
    view: str
    sales_by_month_and_quarter: CategoryChart
    sales_by_channel: BreakdownChart
    sales_by_product_group: BreakdownChart
    sales_by_territory: BreakdownChart
    this_year_vs_last_year: CategoryChart
    percent_change_vs_last_year: CategoryChart
    summary: Table


class BalanceSheetPage(BaseModel):
    year: int
    years: list[int]
    kpis: list[Kpi]
    table: Table
    assets: BreakdownChart
    liabilities: BreakdownChart
    assets_waterfall: WaterfallChart
    liabilities_waterfall: WaterfallChart


class ActivityCharts(BaseModel):
    name: str
    total_in: float
    total_out: float
    cash_in: BreakdownChart
    cash_out: BreakdownChart


class CashFlowPage(BaseModel):
    year: int
    years: list[int]
    table: Table
    category: BreakdownChart
    by_type: WaterfallChart
    activities: list[ActivityCharts]


class InvoiceRow(BaseModel):
    invoice_number: str
    due_date: date
    amount: float
    bucket: str
    days_past_due: int


class CustomerAging(BaseModel):
    customer: str
    total: float
    buckets: dict[str, float]
    invoices: list[InvoiceRow]


class UpcomingInvoice(BaseModel):
    customer: str
    invoice_number: str
    due_date: date
    days_left: int
    amount: float


class TrialBalancePage(BaseModel):
    as_of: date
    kpis: list[Kpi]
    customer_names: list[str]
    aging_summary: Table
    aging_chart: BreakdownChart
    customers: list[CustomerAging]
    upcoming: list[UpcomingInvoice]


class SalesOverTime(BaseModel):
    categories: list[str]
    total_sales: list[float]
    previous_highest: list[float]
    rolling_average: list[float]
    drilldown: list[DrilldownSeries]
    point_drilldown: list[str]  # drilldown id per month (parallel to categories)


class TransactionRow(BaseModel):
    date: date
    city: str
    territory: str
    product: str
    customer: str
    total_sales: float
    total_profit: float
    profit_margin: float


class FilterOptions(BaseModel):
    territories: list[str]
    channels: list[str]
    product_groups: list[str]
    min_date: date  # first and last sale in the database
    max_date: date
    start: date  # the period these results cover
    end: date


class RevenueInsightsPage(BaseModel):
    kpis: list[Kpi]
    filters: FilterOptions
    sales_over_time: SalesOverTime
    cumulative_by_month: WaterfallChart
    top_customers: BreakdownChart
    transactions: list[TransactionRow]
    total_transactions: int
