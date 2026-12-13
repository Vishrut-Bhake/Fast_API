"""The numbers must add up, and every drilldown id must lead somewhere."""
import pytest


def drilldown_ids(chart: dict) -> tuple[set[str], set[str]]:
    """(ids that points ask for, ids that the chart provides)."""
    wanted = {p["drilldown"] for p in chart["data"] if p.get("drilldown")}
    wanted |= {p["drilldown"] for s in chart["drilldown"] for p in s["data"] if p.get("drilldown")}
    return wanted, {s["id"] for s in chart["drilldown"]}


def assert_drillable(chart: dict):
    wanted, provided = drilldown_ids(chart)
    assert wanted, f"{chart['name']} has no drilldown"
    assert wanted <= provided, f"{chart['name']}: missing drilldown {wanted - provided}"


def get(client, headers, path, **params):
    response = client.get(f"/dashboard/{path}", headers=headers, params=params)
    assert response.status_code == 200, response.text
    return response.json()


def test_income_statement_adds_up(client, viewer):
    page = get(client, viewer, "income-statement", year=2017)
    revenue = page["kpis"][0]["value"]
    assert revenue == pytest.approx(sum(p["y"] for p in page["revenue_by_channel"]["data"]), abs=1)
    assert revenue == pytest.approx(sum(p["y"] for p in page["revenue_by_month"]["data"]), abs=1)
    assert revenue == pytest.approx(sum(p["y"] for p in page["revenue_by_quarter"]["data"]), abs=1)
    stacked = sum(v for s in page["revenue_by_month_and_channel"]["series"] for v in s["data"])
    assert revenue == pytest.approx(stacked, abs=1)
    labels = {r["label"]: r["values"] for r in page["summary"]["rows"]}
    assert labels["Total Revenues"][0] == pytest.approx(revenue, abs=1)
    assert labels["Net Profit"][0] == pytest.approx(labels["Gross Profit"][0] - labels["Total Operating Expenses"][0], abs=1)
    assert labels["Total Revenues"][2] == pytest.approx(labels["Total Revenues"][0] - labels["Total Revenues"][1], abs=1)
    waterfall = page["actuals_waterfall"]["data"]
    assert waterfall[-1]["is_sum"] is True
    assert sum(p["y"] for p in waterfall) == pytest.approx(labels["Net Profit"][0], abs=1)


def test_income_statement_drilldowns(client, viewer):
    page = get(client, viewer, "income-statement", year=2016)
    for name in ("revenue_by_channel", "revenue_vs_expenses", "revenue_by_month", "revenue_by_quarter"):
        assert_drillable(page[name])
    quarters = page["revenue_by_quarter"]
    q1 = next(s for s in quarters["drilldown"] if s["id"] == "q-1")
    assert [p["name"] for p in q1["data"]] == ["Jan", "Feb", "Mar"]  # quarter -> its three months


def test_first_year_has_no_previous_year(client, viewer):
    page = get(client, viewer, "income-statement", year=2015)
    total = next(r for r in page["summary"]["rows"] if r["label"] == "Total Revenues")
    assert total["values"][1] == 0 and total["values"][3] is None  # no LY, so no % change


def test_financial_details_views(client, viewer):
    actuals = get(client, viewer, "financial-details", year=2017, view="actuals")
    pct = get(client, viewer, "financial-details", year=2017, view="pct_to_revenue")
    vs_ly = get(client, viewer, "financial-details", year=2017, view="vs_last_year")
    def row(page):
        return next(r for r in page["summary"]["rows"] if r["label"] == "Total Revenues")

    assert row(pct)["values"] == [100.0] * 5
    assert row(actuals)["values"][4] == pytest.approx(sum(row(actuals)["values"][:4]), abs=1)
    prev = get(client, viewer, "financial-details", year=2016)
    assert row(vs_ly)["values"][4] == pytest.approx(row(actuals)["values"][4] - row(prev)["values"][4], abs=1)
    for name in ("sales_by_channel", "sales_by_product_group", "sales_by_territory"):
        assert_drillable(actuals[name])
    assert sum(p["y"] for p in actuals["sales_by_territory"]["data"]) == pytest.approx(row(actuals)["values"][4], abs=1)


def test_financial_details_rejects_unknown_view(client, viewer):
    assert client.get("/dashboard/financial-details", params={"view": "zzz"}, headers=viewer).status_code == 404


def test_balance_sheet_balances_every_year(client, analyst):
    for year in (2015, 2016, 2017, 2018):
        page = get(client, analyst, "balance-sheet", year=year)
        rows = {r["label"]: r["values"] for r in page["table"]["rows"]}
        i = page["years"].index(year)
        assert rows["Total Assets"][i] == pytest.approx(rows["Total Liabilities and Owner's Equity"][i], abs=0.01)
    page = get(client, analyst, "balance-sheet", year=2017)
    assert {k["label"]: k["value"] for k in page["kpis"]} == {"Total Assets": 35896, "Total Liabilities": 15628}
    assert_drillable(page["assets"])
    assert_drillable(page["liabilities"])
    assert page["assets_waterfall"]["data"][-1]["is_sum"]


def test_cash_flow_matches_the_report(client, analyst):
    page = get(client, analyst, "cash-flow", year=2018)
    totals = {a["name"]: (a["total_in"], a["total_out"]) for a in page["activities"]}
    assert totals["Operations"] == (1212411, 953734)
    assert totals["Investing"] == (58767, 131175)
    assert totals["Financing"] == (96195, 152164)
    assert_drillable(page["category"])
    for activity in page["activities"]:
        assert sum(p["y"] for p in activity["cash_in"]["data"]) == pytest.approx(activity["total_in"], abs=1)
        assert sum(p["y"] for p in activity["cash_out"]["data"]) == pytest.approx(activity["total_out"], abs=1)
    net = next(r for r in page["table"]["rows"] if r["label"] == "Net Change in Cash")
    assert net["values"][-1] == pytest.approx(sum(a - b for a, b in totals.values()), abs=1)


def test_trial_balance_aging(client, analyst):
    page = get(client, analyst, "trial-balance", as_of="2018-12-31")
    value = next(k["value"] for k in page["kpis"] if k["label"] == "Invoices Value")
    count = next(k["value"] for k in page["kpis"] if k["label"] == "Outstanding Invoices")
    assert sum(r["values"][0] for r in page["aging_summary"]["rows"][:-1]) == pytest.approx(value, abs=1)
    assert sum(c["total"] for c in page["customers"]) == pytest.approx(value, abs=1)
    assert sum(len(c["invoices"]) for c in page["customers"]) == count
    assert_drillable(page["aging_chart"])
    assert all(u["days_left"] >= 0 for u in page["upcoming"])

    later = get(client, analyst, "trial-balance", as_of="2019-06-30")
    assert later["aging_chart"]["data"][-1]["y"] > page["aging_chart"]["data"][-1]["y"]  # more is 90+ days late

    name = page["customer_names"][0]
    one = get(client, analyst, "trial-balance", customer=name)
    assert [c["customer"] for c in one["customers"]] == [name]


def test_revenue_insights_and_filters(client, viewer):
    page = get(client, viewer, "revenue-insights")
    sales = next(k["value"] for k in page["kpis"] if k["label"] == "Total Sales")
    over = page["sales_over_time"]
    assert sum(over["total_sales"]) == pytest.approx(sales, abs=1)
    assert len(over["categories"]) == len(over["total_sales"]) == len(over["previous_highest"]) == len(over["rolling_average"])
    for i, highest in enumerate(over["previous_highest"][1:], start=1):
        assert highest == pytest.approx(max(over["total_sales"][:i]), abs=0.01)  # best month before this one
    provided = {s["id"] for s in over["drilldown"]}
    assert set(over["point_drilldown"]) <= provided
    assert_drillable(page["top_customers"])
    assert len(page["top_customers"]["data"]) == 5
    assert page["total_transactions"] >= len(page["transactions"]) > 0

    filtered = get(client, viewer, "revenue-insights", territory="Tasmania")
    filtered_sales = next(k["value"] for k in filtered["kpis"] if k["label"] == "Total Sales")
    assert 0 < filtered_sales < sales
    assert all(t["territory"] == "Tasmania" for t in filtered["transactions"])

    narrow = client.get(
        "/dashboard/revenue-insights", headers=viewer,
        params={"start": "2018-01-01", "end": "2018-01-31", "channel": ["Export", "Wholesale"]},
    ).json()
    assert len(narrow["sales_over_time"]["categories"]) == 1
    assert narrow["cumulative_by_month"]["data"][-1]["is_sum"]


def test_year_must_be_a_sensible_number(client, viewer):
    assert client.get("/dashboard/income-statement", params={"year": 1}, headers=viewer).status_code == 422


def test_defaults_come_from_the_data_not_from_code(client, viewer, analyst):
    # No year given -> the latest year in the database.
    assert get(client, viewer, "income-statement")["year"] == 2018
    assert get(client, analyst, "cash-flow")["year"] == 2018

    # No dates given -> the last 12 months of sales.
    filters = get(client, viewer, "revenue-insights")["filters"]
    assert filters["min_date"] == "2015-01-01" and filters["max_date"] == "2018-12-31"
    assert (filters["start"], filters["end"]) == ("2018-01-01", "2018-12-31")

    # Invoices are aged as of the last day with sales.
    assert get(client, analyst, "trial-balance")["as_of"] == "2018-12-31"


def test_statement_sections_come_from_the_stored_lines(client, analyst):
    labels = [r["label"] for r in get(client, analyst, "balance-sheet", year=2017)["table"]["rows"]]
    assert {"Current Assets", "Total Current Liabilities", "Owner's Equity"} <= set(labels)
    cash = [r["label"] for r in get(client, analyst, "cash-flow", year=2018)["table"]["rows"]]
    assert {"Operations", "Investing", "Financing"} <= set(cash)
