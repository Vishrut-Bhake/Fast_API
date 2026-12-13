from collections import defaultdict

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.finance.financial_repo import FinancialRepository
from app.repositories.finance.sales_repo import SalesRepository
from app.schemas.dashboard.page_schema import BalanceSheetPage
from app.services.dashboard.helpers import (
    breakdown,
    drill,
    kpi,
    point,
    row,
    table,
    waterfall,
)


async def build(session: AsyncSession, year: int) -> BalanceSheetPage:
    years = await SalesRepository(session).years()
    lines = await FinancialRepository(session).lines("balance")

    # amounts[(section, item)][year]
    amounts: dict[tuple[str, str], dict[int, float]] = defaultdict(dict)
    order: dict[str, list[str]] = defaultdict(list)
    kind_of: dict[str, str] = {}  # section -> asset | liability | equity (sections keep their stored order)
    for line in lines:
        kind_of.setdefault(line.section, line.kind)
        amounts[(line.section, line.item)][line.year] = line.amount
        if line.item not in order[line.section]:
            order[line.section].append(line.item)

    ASSET_SECTIONS = [s for s, k in kind_of.items() if k == "asset"]
    LIABILITY_SECTIONS = [s for s, k in kind_of.items() if k in ("liability", "equity")]
    liabilities_only = [s for s, k in kind_of.items() if k == "liability"]

    def section_total(section: str, y: int) -> float:
        return sum(amounts[(section, item)].get(y, 0) for item in order[section])

    def group_total(sections: list[str], y: int) -> float:
        return sum(section_total(s, y) for s in sections)

    rows = [row("Assets", [None] * len(years), level=0, bold=True)]
    for section in ASSET_SECTIONS:
        rows.append(row(section, [None] * len(years), level=1, bold=True))
        rows += [row(item, [amounts[(section, item)].get(y) for y in years]) for item in order[section]]
        rows.append(row(f"Total {section}", [section_total(section, y) for y in years], level=1, bold=True))
    rows.append(row("Total Assets", [group_total(ASSET_SECTIONS, y) for y in years], level=0, bold=True))
    rows.append(row("Liabilities and Owner's Equity", [None] * len(years), level=0, bold=True))
    for section in LIABILITY_SECTIONS:
        rows.append(row(section, [None] * len(years), level=1, bold=True))
        rows += [row(item, [amounts[(section, item)].get(y) for y in years]) for item in order[section]]
        rows.append(row(f"Total {section}", [section_total(section, y) for y in years], level=1, bold=True))
    rows.append(row("Total Liabilities and Owner's Equity",
                    [group_total(LIABILITY_SECTIONS, y) for y in years], level=0, bold=True))

    def donut(name: str, sections: list[str]):
        return breakdown(
            name,
            [point(s, section_total(s, year), f"{name}-{s}") for s in sections],
            [drill(f"{name}-{s}", s, [point(i, amounts[(s, i)].get(year, 0)) for i in order[s]]) for s in sections],
        )

    return BalanceSheetPage(
        year=year,
        years=years,
        kpis=[
            kpi("Total Assets", group_total(ASSET_SECTIONS, year)),
            kpi("Total Liabilities", group_total(liabilities_only, year)),
        ],
        table=table([str(y) for y in years], rows),
        assets=donut("Total Assets", ASSET_SECTIONS),
        liabilities=donut("Total Liabilities & Owner's Equity", LIABILITY_SECTIONS),
        assets_waterfall=waterfall(
            "Total Assets", [(s, section_total(s, year)) for s in ASSET_SECTIONS],
            "Total Assets"),
        liabilities_waterfall=waterfall(
            "Total Liabilities & Owner's Equity", [(s, section_total(s, year)) for s in LIABILITY_SECTIONS],
            "Total"),
    )
