"""Building blocks shared by every dashboard page. The Angular app turns these into
Highcharts options; `drilldown` ids point at entries in the chart's `drilldown` list."""
from typing import Literal

from pydantic import BaseModel, Field


class Point(BaseModel):
    name: str
    y: float
    drilldown: str | None = None  # id of the series to open when this point is clicked


class DrilldownSeries(BaseModel):
    id: str
    name: str
    data: list[Point]


class BreakdownChart(BaseModel):
    """One series of named points (pie, donut, column, bar) with optional drilldown levels."""

    name: str
    data: list[Point]
    drilldown: list[DrilldownSeries] = Field(default_factory=list)


class Series(BaseModel):
    name: str
    data: list[float | None]


class CategoryChart(BaseModel):
    """Several series over shared categories (stacked columns, grouped columns)."""

    categories: list[str]
    series: list[Series]


class WaterfallPoint(BaseModel):
    name: str
    y: float = 0
    is_sum: bool = False  # draws the running total instead of a step


class WaterfallChart(BaseModel):
    name: str
    data: list[WaterfallPoint]


class Kpi(BaseModel):
    label: str
    value: float
    kind: Literal["currency", "number", "percent"] = "number"


class TableRow(BaseModel):
    label: str
    values: list[float | None]
    level: int = 1  # indentation: 0 = heading, 1 = group, 2 = item
    bold: bool = False


class Table(BaseModel):
    columns: list[str]
    rows: list[TableRow]
