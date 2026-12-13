"""The six report pages. Authorization by role:

  viewer  -> income statement, financial details, revenue insights
  analyst -> + balance sheet, cash flow, trial balance
"""
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_async_session
from app.core.exception import NotFoundError
from app.core.security import require_role
from app.models.user.user_model import Role
from app.repositories.finance.sales_repo import SalesRepository
from app.schemas.dashboard.page_schema import (
    BalanceSheetPage,
    CashFlowPage,
    FinancialDetailsPage,
    IncomeStatementPage,
    RevenueInsightsPage,
    TrialBalancePage,
)
from app.services.dashboard import (
    balance_sheet,
    cash_flow,
    financial_details,
    income_statement,
    revenue_insights,
    trial_balance,
)

router = APIRouter()

viewer = Depends(require_role(Role.viewer))
analyst = Depends(require_role(Role.analyst))


async def selected_year(
    year: int | None = Query(None, ge=2000, le=2100, description="Selected year (default: latest year with data)"),
    db: AsyncSession = Depends(get_async_session),
) -> int:
    if year is not None:
        return year
    years = await SalesRepository(db).years()
    if not years:
        raise NotFoundError("No data loaded. Run `alembic upgrade head`.")
    return years[-1]


Year = Depends(selected_year)


@router.get("/income-statement", response_model=IncomeStatementPage, dependencies=[viewer])
async def get_income_statement(year: int = Year, db: AsyncSession = Depends(get_async_session)):
    return await income_statement.build(db, year)


@router.get("/financial-details", response_model=FinancialDetailsPage, dependencies=[viewer])
async def get_financial_details(
    year: int = Year,
    view: str = Query("actuals", description="actuals | vs_last_year | pct_to_revenue"),
    db: AsyncSession = Depends(get_async_session),
):
    return await financial_details.build(db, year, view)


@router.get("/revenue-insights", response_model=RevenueInsightsPage, dependencies=[viewer])
async def get_revenue_insights(
    start: date | None = Query(None),
    end: date | None = Query(None),
    territory: list[str] | None = Query(None),
    channel: list[str] | None = Query(None),
    product_group: list[str] | None = Query(None),
    db: AsyncSession = Depends(get_async_session),
):
    return await revenue_insights.build(db, start, end, territory, channel, product_group)


@router.get("/balance-sheet", response_model=BalanceSheetPage, dependencies=[analyst])
async def get_balance_sheet(year: int = Year, db: AsyncSession = Depends(get_async_session)):
    return await balance_sheet.build(db, year)


@router.get("/cash-flow", response_model=CashFlowPage, dependencies=[analyst])
async def get_cash_flow(year: int = Year, db: AsyncSession = Depends(get_async_session)):
    return await cash_flow.build(db, year)


@router.get("/trial-balance", response_model=TrialBalancePage, dependencies=[analyst])
async def get_trial_balance(
    as_of: date | None = Query(None, description="Age invoices as of this date"),
    customer: str | None = Query(None),
    db: AsyncSession = Depends(get_async_session),
):
    return await trial_balance.build(db, as_of, customer)
