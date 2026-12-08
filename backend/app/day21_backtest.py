"""Evaluate the deployed day-21 functions on paired monthly GBP observations."""

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

from app.day21_revenue import METHODS, predict
from app.forecast_metrics import percentage_errors
from app.model_series import indexed_month, month_index


def evaluate(sales_path, profile_path, baseline_paths, comparison_start):
    profile = json.loads(profile_path.read_bytes())
    with sales_path.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    if digest != profile["canonical_sha256"]:
        raise ValueError("Sales CSV does not match the coverage profile")
    complete = set(profile["coverage"]["complete_months"])
    month_index(comparison_start)
    forecasts = defaultdict(dict)
    for path in baseline_paths:
        with path.open(encoding="utf-8-sig", newline="") as source:
            for row in csv.DictReader(source):
                month, product = row["month"], row["product"]
                forecast, actual = int(row["forecast_units"]), int(row["actual_units"])
                if (
                    month not in complete
                    or not product
                    or product in forecasts[month]
                    or min(forecast, actual) < 0
                ):
                    raise ValueError("Expected unique, nonnegative forecasts for complete months")
                forecasts[month][product] = (forecast, actual)
    if not forecasts or not min(forecasts) < comparison_start <= max(forecasts):
        raise ValueError("Expected selection months followed by historical comparison months")
    products = {product for rows in forecasts.values() for product in rows}
    days = defaultdict(int)
    with sales_path.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            product = row["product_id"]
            if product in products:
                days[date.fromisoformat(row["sale_date"]), product] += int(
                    Decimal(row["revenue"]) * 10000
                )
    daily_by_month = defaultdict(list)
    for (day, product), value in days.items():
        daily_by_month[day.isoformat()[:7]].append((day, product, value))
    totals = defaultdict(lambda: [0, 0, 0, 0])
    for label, baseline in sorted(forecasts.items()):
        current = date.fromisoformat(label + "-01")
        index = month_index(label)
        if not {indexed_month(i) for i in range(index - 3, index)} <= complete:
            raise ValueError(f"Incomplete prior months for {label}")
        realized = defaultdict(int)
        for _, product, value in daily_by_month[label]:
            realized[product] += value
        if any(actual != realized[product] for product, (_, actual) in baseline.items()):
            raise ValueError(
                f"Forecast artifact and sales do not have the same actuals for {label}"
            )
        known = [
            row
            for i in range(index - 12, index + 1)
            for row in daily_by_month[indexed_month(i)]
            if row[0] <= current.replace(day=21)
        ]
        amounts = {product: forecast for product, (forecast, _) in baseline.items()}
        partition = "selection" if label < comparison_start else "historical_comparison"
        for method in METHODS:
            for row in predict(current, amounts, known, complete_history=complete, method=method):
                actual = realized[row["product"]]
                error = row["forecast_units"] - actual
                aggregate = totals[partition, method]
                aggregate[0] += actual
                aggregate[1] += abs(error)
                aggregate[2] += error
                aggregate[3] += 1
    partitions = {
        partition: {
            method: {
                "observations": totals[partition, method][3],
                **percentage_errors(*totals[partition, method][:3]),
            }
            for method in METHODS
        }
        for partition in ("selection", "historical_comparison")
    }
    return {
        "canonical_sha256": digest,
        "comparison_start": comparison_start,
        "evidence_kind": "historical",
        "partitions": partitions,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "profile_path", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--baseline", type=Path, action="append", required=True)
    parser.add_argument("--comparison-start", required=True)
    args = parser.parse_args()
    result = evaluate(args.sales_path, args.profile_path, args.baseline, args.comparison_start)
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(result, output, indent=2, allow_nan=False)
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
