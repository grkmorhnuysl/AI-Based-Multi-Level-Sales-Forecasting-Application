"""Separate the April 2011 WAPE denominator from observed order-flow changes."""

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from app.canonical_csv import money_units

MONTHS = ("2010-04", "2011-03", "2011-04", "2011-05", "2011-11")
UK_HOLIDAYS = {
    "2010-04": ("2010-04-02", "2010-04-05"),
    "2011-04": ("2011-04-22", "2011-04-25", "2011-04-29"),
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def transaction_summary(path):
    months = {month: defaultdict(lambda: [0, 0]) for month in MONTHS}
    dates = defaultdict(Counter)
    products = defaultdict(set)
    customers = defaultdict(set)
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            day = row["sale_date"][:10]
            month = day[:7]
            if month not in months:
                continue
            customer = row["customer_id"].strip()
            value = money_units(row["revenue"])
            key = row["invoice_no"], day, customer
            invoice = months[month][key]
            invoice[0] += value
            invoice[1] += int(row["quantity"])
            if row["country"] == "United Kingdom":
                dates[month][day] += value
            if customer:
                customers[month].add(customer)
            if row["product_id"]:
                products[month].add(row["product_id"])

    report = {}
    for month, invoices in months.items():
        sold = len(invoices)
        if not sold:
            raise ValueError(f"No invoice events in {month}")
        value = sum(x[0] for x in invoices.values())
        quantity = sum(x[1] for x in invoices.values())
        values = sorted((x[0] for x in invoices.values()), reverse=True)
        report[month] = {
            "sales_gbp": value / 10000,
            "invoice_events": sold,
            "items_per_invoice": quantity / sold,
            "sale_amount_per_unit_gbp": value / (10000 * quantity),
            "top_five_invoices_revenue_share_percent": 100 * sum(values[:5]) / value,
            "active_known_buyers": len(customers[month]),
            "active_products": len(products[month]),
            "uk_positive_sales_days": len(dates[month]),
            "uk_bank_holiday_gross_gbp": {
                day: dates[month][day] / 10000 for day in UK_HOLIDAYS.get(month, ())
            },
        }
    return report, {
        "customers_active_march_absent_april": len(
            customers["2011-03"] - customers["2011-04"]
        ),
        "customers_active_april_absent_march": len(
            customers["2011-04"] - customers["2011-03"]
        ),
        "products_active_march_absent_april": len(
            products["2011-03"] - products["2011-04"]
        ),
        "products_active_april_absent_march": len(
            products["2011-04"] - products["2011-03"]
        ),
    }


def cohort_errors(path):
    calendar = read_json(path / "phase2-calendar-exposure.json")["2010-11"]
    product = read_json(path / "pooled-absolute-all-horizons.json")
    customer = read_json(path / "weekly-factor-all-horizons.json")
    methods = {
        **{
            scope: calendar[scope]["weekday_exposure"]
            for scope in ("company", "country")
        },
        "product": product["scopes"]["product"]["horizons"][
            "pooled_conditional_median"
        ],
        "customer": customer["scopes"]["customer"]["fixed"]["2010-11"]["12"][
            "factor_12_level_blend"
        ],
    }
    result = {}
    for scope, scores in methods.items():
        result[scope] = {}
        for step in ("4", "5", "6", "12"):
            m = scores["step"][step]
            absolute = m["mae"] * m["observations"]
            actual = 100 * absolute / m["wape_percent"]
            result[scope][step] = {
                "wape_percent": m["wape_percent"],
                "absolute_error_gbp": absolute,
                "actual_gbp": actual,
                "bias_percent": m["bias_percent"],
                "zero_actuals": m["zero_actuals"],
            }
        april = result[scope]["5"]
        november = result[scope]["12"]
        april["wape_reusing_november_denominator_diagnostic"] = (
            100 * april["absolute_error_gbp"] / november["actual_gbp"]
        )
    return result


def main():
    path = Path("artifacts/evaluations/goal-academic")
    source, turnover = transaction_summary(Path("data/canonical/online_retail_II.csv"))
    metrics = cohort_errors(path)
    for step, month in (
        ("4", "2011-03"),
        ("5", "2011-04"),
        ("6", "2011-05"),
        ("12", "2011-11"),
    ):
        if (
            abs(metrics["company"][step]["actual_gbp"] - source[month]["sales_gbp"])
            > 0.01
        ):
            raise ValueError(f"Historical company total did not reconcile for {month}")
    with (path / "retail-april-diagnostics.json").open("x", encoding="utf-8") as handle:
        json.dump(
            {"source": source, "turnover": turnover, "metrics": metrics},
            handle,
            indent=2,
        )
        handle.write("\n")


if __name__ == "__main__":
    main()
