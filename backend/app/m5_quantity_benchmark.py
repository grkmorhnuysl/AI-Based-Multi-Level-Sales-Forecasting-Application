"""Run the fixed-origin annual comparison on M5 item unit sales."""

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

from app.baselines import future_months
from app.forecast_jobs import EXPERIMENT
from app.forecast_promotion import REFERENCE, annual_experiment, evaluate_scope, predict_candidates
from app.model_series import Snapshot, covered_series
from app.pooled_features import prepare_pooled_features


def read_monthly_units(calendar_path, sales_path, start, end, store_id=None):
    first = date.fromisoformat(start + "-01")
    last = date.fromisoformat(end + "-01")
    if last.month == 12:
        stop = date(last.year + 1, 1, 1)
    else:
        stop = date(last.year, last.month + 1, 1)
    with calendar_path.open(encoding="utf-8-sig", newline="") as source:
        days = [
            (day, row["d"])
            for row in csv.DictReader(source)
            if first <= (day := date.fromisoformat(row["date"])) < stop
        ]
    expected = [first + timedelta(days=offset) for offset in range((stop - first).days)]
    if [day for day, _ in days] != expected or len({label for _, label in days}) != len(days):
        raise ValueError("M5 calendar does not cover the complete scoring period")

    products = defaultdict(lambda: defaultdict(int))
    stores_by_product = set()
    with sales_path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.reader(source)
        headings = next(rows)
        columns = {name: index for index, name in enumerate(headings)}
        item = columns["item_id"]
        store = columns["store_id"]
        day_columns = [(day.isoformat()[:7], columns[label]) for day, label in days]
        for row in rows:
            if store_id is not None and row[store] != store_id:
                continue
            if len(row) != len(headings):
                raise ValueError("Incomplete M5 item/store series")
            key = (row[item], row[store])
            if key in stores_by_product:
                raise ValueError("Duplicate M5 item/store series")
            stores_by_product.add(key)
            monthly = products[row[item]]
            for month, index in day_columns:
                quantity = int(row[index])
                if quantity < 0:
                    raise ValueError("M5 unit sales must be nonnegative")
                if quantity:
                    # The shared scoring pipeline consumes four-decimal fixed-point values.
                    monthly[month] += quantity * 10_000
    snapshot = Snapshot(
        frozenset(month for month, _ in day_columns),
        frozenset(),
        {"product": {key: dict(value) for key, value in products.items()}},
    )
    return snapshot, len(stores_by_product)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def test_diagnostics(snapshot, config, selected):
    entities = prepare_pooled_features(snapshot, config, "product").eligible_entities
    fit = config["test_fit"]
    months = future_months(fit["end"], config["test"]["horizon"])
    methods = tuple(dict.fromkeys((REFERENCE, selected)))
    month_volume = [0] * len(months)
    monthly_error = {method: [0] * len(months) for method in methods}
    item_counts = Counter({"improved": 0, "tied": 0, "worsened": 0})
    for entity in entities:
        source = snapshot.series["product"][entity]
        training = covered_series(source, snapshot.complete, fit["start"], fit["end"])
        forecasts = predict_candidates(training, len(months))
        totals = dict.fromkeys(methods, 0)
        for index, month in enumerate(months):
            actual = source.get(month, 0)
            month_volume[index] += actual
            for method in methods:
                error = abs(actual - forecasts[method][index])
                monthly_error[method][index] += error
                totals[method] += error
        difference = totals[selected] - totals[REFERENCE]
        if difference < 0:
            item_counts["improved"] += 1
        elif difference > 0:
            item_counts["worsened"] += 1
        else:
            item_counts["tied"] += 1
    return {
        "items_by_error_change": dict(item_counts),
        "monthly_wape_percent": {
            month: {
                method: 100 * monthly_error[method][index] / volume if volume else None
                for method in methods
            }
            for index, (month, volume) in enumerate(zip(months, month_volume, strict=True))
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("calendar", type=Path)
    parser.add_argument("sales", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--start", default="2012-12", help="First full fiscal year")
    parser.add_argument("--store", help="Limit the comparison to one complete M5 store")
    args = parser.parse_args()
    config = annual_experiment(EXPERIMENT, args.start)
    snapshot, row_count = read_monthly_units(
        args.calendar,
        args.sales,
        config["development_fit"]["start"],
        config["test"]["end"],
        args.store,
    )
    if args.store and row_count != 3049:
        raise ValueError("A complete M5 store must contain 3,049 item series")
    if not args.store and row_count != 30_490:
        raise ValueError("The complete M5 input must contain 30,490 item/store series")
    result = evaluate_scope(snapshot, config, "product")
    for partition in ("validation", "test"):
        for values in result[partition].values():
            values["mae_units"] = values.pop("mae_gbp")
            values["rmse_units"] = values.pop("rmse_gbp")
    output = {
        "dataset": "M5 Forecasting Accuracy",
        "measure": "units",
        "level": "item within store" if args.store else "item across stores",
        "store": args.store,
        "calendar_sha256": digest(args.calendar),
        "sales_sha256": digest(args.sales),
        "item_store_series": row_count,
        "items": len(snapshot.series["product"]),
        "development_fit": config["development_fit"],
        "validation": config["validation"],
        "test_fit": config["test_fit"],
        "test": config["test"],
        "result": result,
        "diagnostics": test_diagnostics(snapshot, config, result["selected_on_validation"]),
    }
    args.output.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
