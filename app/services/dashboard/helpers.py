"""Small builders so each page service reads like a description of its charts."""
from app.schemas.dashboard.chart_schema import (
    BreakdownChart,
    CategoryChart,
    DrilldownSeries,
    Kpi,
    Point,
    Series,
    Table,
    TableRow,
    WaterfallChart,
    WaterfallPoint,
)

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
QUARTERS = ["Q1", "Q2", "Q3", "Q4"]


def r2(value: float | None) -> float:
    return round(float(value or 0), 2)


def quarter_of(month: int) -> int:
    return (month - 1) // 3 + 1


def months_in(quarter: int) -> range:
    return range((quarter - 1) * 3 + 1, quarter * 3 + 1)


def pct_change(current: float, previous: float) -> float | None:
    return round((current - previous) / abs(previous) * 100, 2) if previous else None


def point(name: str, value: float, drilldown: str | None = None) -> Point:
    return Point(name=name, y=r2(value), drilldown=drilldown)


def drill(series_id: str, name: str, points: list[Point]) -> DrilldownSeries:
    return DrilldownSeries(id=series_id, name=name, data=points)


def breakdown(name: str, points: list[Point], drilldowns: list[DrilldownSeries] | None = None) -> BreakdownChart:
    return BreakdownChart(name=name, data=points, drilldown=drilldowns or [])


def category_chart(categories: list[str], series: dict[str, list[float | None]]) -> CategoryChart:
    return CategoryChart(
        categories=categories,
        series=[Series(name=name, data=[None if v is None else r2(v) for v in data]) for name, data in series.items()],
    )


def waterfall(name: str, steps: list[tuple[str, float]], total_label: str) -> WaterfallChart:
    data = [WaterfallPoint(name=label, y=r2(value)) for label, value in steps]
    data.append(WaterfallPoint(name=total_label, is_sum=True))
    return WaterfallChart(name=name, data=data)


def kpi(label: str, value: float, kind: str = "number") -> Kpi:
    return Kpi(label=label, value=r2(value), kind=kind)


def row(label: str, values: list[float | None], level: int = 2, bold: bool = False) -> TableRow:
    return TableRow(label=label, values=[None if v is None else r2(v) for v in values], level=level, bold=bold)


def table(columns: list[str], rows: list[TableRow]) -> Table:
    return Table(columns=columns, rows=rows)


def by_quarter_series(values_by_month: dict[int, float | None]) -> dict[str, list[float | None]]:
    """Spread 12 monthly values over four series (one per quarter) so columns are coloured by quarter."""
    return {
        f"Q{q}": [values_by_month.get(m) if quarter_of(m) == q else None for m in range(1, 13)]
        for q in range(1, 5)
    }
