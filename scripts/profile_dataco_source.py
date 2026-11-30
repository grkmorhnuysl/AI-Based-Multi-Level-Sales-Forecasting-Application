"""Inspect official DataCo coverage without retaining the source's personal columns."""

import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path

SHA256 = "fa6d022ed437155e1a2f0378710602848703c8a7f203f7ff5d77805bf8480aa6"
COMPLETED_STATUSES = {"COMPLETE", "CLOSED"}
DIMENSIONS = {
    "country": "Order Country",
    "product": "Product Card Id",
    "customer": "Order Customer Id",
}


def profile(stream):
    reader = csv.DictReader(stream)
    row_months, status, contradictions = Counter(), Counter(), Counter()
    by_status_month, month_days = defaultdict(Counter), defaultdict(set)
    orders, lines = set(), set()
    active_months = {scope: defaultdict(set) for scope in DIMENSIONS}
    for row in reader:
        date_text = row["order date (DateOrders)"].split()[0]
        day = datetime.strptime(date_text, "%m/%d/%Y").date().isoformat()
        month = day[:7]
        month_days[month].add(day)
        row_months[month] += 1
        state = row["Order Status"]
        status[state] += 1
        by_status_month[month][state] += 1
        orders.add(row["Order Id"])
        lines.add(row["Order Item Id"])
        if row["Customer Id"] != row["Order Customer Id"]:
            contradictions["customer_reference"] += 1
        if row["Order Item Cardprod Id"] != row["Product Card Id"]:
            contradictions["product_reference"] += 1
        predicted = Decimal(row["Order Item Product Price"]) * int(
            row["Order Item Quantity"]
        )
        if abs(Decimal(row["Sales"]) - predicted) > Decimal("0.01"):
            contradictions["quantity_times_price"] += 1
        if state in COMPLETED_STATUSES:
            for scope, field in DIMENSIONS.items():
                active_months[scope][row[field]].add(month)
    development = {f"2015-{month:02}" for month in range(1, 13)}
    return {
        "source_doi": "10.17632/8gx2fvg2k6.5",
        "sha256": SHA256,
        "rows": sum(row_months.values()),
        "orders": len(orders),
        "unique_line_ids": len(lines),
        "status": dict(status),
        "schema_checks": dict(contradictions),
        "coverage": {
            month: {
                "first_day": min(month_days[month]),
                "last_day": max(month_days[month]),
                "days_observed": len(month_days[month]),
                "rows": rows,
                **{
                    s.lower(): by_status_month[month][s]
                    for s in sorted(COMPLETED_STATUSES)
                },
            }
            for month, rows in sorted(row_months.items())
        },
        "dimensions_with_complete_or_closed_orders": {
            scope: {
                "total": len(entities),
                "first_year_six_active": sum(
                    len(months & development) >= 6 and min(months) == "2015-01"
                    for months in entities.values()
                ),
            }
            for scope, entities in active_months.items()
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.source.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != SHA256:
            raise ValueError("The official file does not match its published SHA-256")
        source.seek(0)
        with io.TextIOWrapper(source, encoding="latin-1", newline="") as stream:
            result = profile(stream)
    with args.output.open("x", encoding="utf-8", newline="\n") as output:
        output.write(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
