"""Run the predeclared Dominick's Oatmeal fixed-origin product pilot."""

import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from app.baselines import future_months
from app.forecast_metrics import ForecastObservation, fixed_horizon_metrics
from app.model_series import month_index

WEEK_ONE_END = date(1989, 9, 20)


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def months_between(start, end):
    return (start, *future_months(start, month_index(end) - month_index(start)))


def write_new(path, document):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(document, indent=2, allow_nan=False) + "\n")


def load_sales(path, start, last):
    sales = defaultdict(Counter)
    stores, weeks = set(), set()
    counts = Counter()
    with ZipFile(path) as archive:
        (csv_file,) = (name for name in archive.namelist() if name.lower().endswith(".csv"))
        with io.TextIOWrapper(archive.open(csv_file), encoding="ascii", newline="") as stream:
            reader = csv.DictReader(stream)
            reader.fieldnames = [name.strip().lower() for name in reader.fieldnames]
            for row in reader:
                week = int(row["week"])
                end = WEEK_ONE_END + timedelta(weeks=week - 1)
                month = end.isoformat()[:7]
                if not start <= month <= last:
                    continue
                weeks.add(week)
                counts["rows"] += 1
                if int(row["ok"]) != 1:
                    counts["source_flagged"] += 1
                    continue
                movement = float(row["move"])
                if movement == 0:
                    continue
                price, bundle = float(row["price"]), float(row["qty"])
                if movement < 0 or price <= 0 or bundle <= 0:
                    counts["nonpositive_movement_price_or_bundle"] += 1
                    continue
                stores.add(row["store"])
                sales[row["upc"]][month] += movement * price / bundle
                counts["positive_valid_sales"] += 1
    seen = Counter((WEEK_ONE_END + timedelta(weeks=number - 1)).isoformat()[:7] for number in weeks)
    for month in months_between(start, last):
        first = date.fromisoformat(month + "-01")
        following = date.fromisoformat(future_months(month, 1)[0] + "-01")
        first_end = first + timedelta(days=(WEEK_ONE_END.weekday() - first.weekday()) % 7)
        expected = ((following - first_end).days - 1) // 7 + 1
        if seen[month] != expected:
            raise ValueError(f"Incomplete observed week-end calendar for {month}")
    return sales, {"counts": dict(counts), "stores": len(stores), "upcs": len(sales)}


def cohort(sales, development):
    recent = months_between(*development)[-12:]
    return tuple(
        sorted(
            upc
            for upc, series in sales.items()
            if min(series) <= recent[0] and sum(series[m] > 0 for m in recent) >= 6
        )
    )


def forecast(history, train_months):
    cycles = history[:, -train_months:].reshape(len(history), train_months // 12, 12)
    recent = cycles[:, -1]
    typical = cycles.mean(axis=1)
    level = typical.mean(axis=1)
    shape = np.divide(typical, level[:, None], out=np.ones_like(typical), where=level[:, None] > 0)
    shape = 0.85 * shape + 0.15
    recent_level = (recent[:, -6:] / shape[:, -6:]).mean(axis=1)
    expected = (0.8 * recent_level + 0.2 * recent.mean(axis=1))[:, None] * shape
    return {
        "seasonal_naive": recent,
        "same_month_two_year_mean": typical,
        "recent_level_calendar_profile": expected,
    }


def evaluate(sales, ids, first, last, targets, methods, *, train_months=24):
    months = months_between(*targets)
    history_months = months_between(first, last)
    history = np.array([[sales[upc][month] for month in history_months] for upc in ids])
    coverage = sum(sales[upc][month] for upc in ids for month in months)
    total = sum(series[month] for series in sales.values() for month in months)
    outputs = forecast(history, train_months)
    scores = {}
    for method in methods:
        estimate = outputs[method]
        scores[method] = fixed_horizon_metrics(
            ForecastObservation(
                "dominicks-oatmeal-annual-v1",
                months[0],
                "product",
                upc,
                last,
                month,
                step,
                sales[upc][month],
                float(estimate[entity_position, step - 1]),
                "USD",
            )
            for step, month in enumerate(months, 1)
            for entity_position, upc in enumerate(ids)
        )
    return {"scopes": scores, "cohort_sales_share": coverage / total, "origin": last}


def selection(report, plan):
    reference = plan["reference"]
    metrics = {name: data["pooled_prefix"][12] for name, data in report["scopes"].items()}
    baseline = metrics[reference]
    candidates = [
        name
        for name in plan["candidates"]
        if baseline["mae"] > 0
        and metrics[name]["mae"]
        <= baseline["mae"] * (1 - plan["selection"]["relative_mae_improvement"])
        and metrics[name]["rmse"] <= baseline["rmse"]
    ]
    return min(candidates, key=lambda name: metrics[name]["mae"], default=reference)


def cohort_hash(ids):
    return hashlib.sha256("\n".join(ids).encode()).hexdigest()


def run(args, plan, identity):
    first, development_end = plan["development"]
    _, validation_end = plan["validation"]
    _, test_end = plan["test"]
    selection_path = args.output / "selection.json"
    if args.stage == "select":
        if selection_path.exists():
            raise FileExistsError(selection_path)
        sales, profile = load_sales(args.source, first, validation_end)
        entities = cohort(sales, plan["development"])
        result = evaluate(
            sales,
            entities,
            first,
            development_end,
            plan["validation"],
            (plan["reference"], *plan["candidates"]),
        )
        method = "recent_level_calendar_profile"
        result["learning_curve"] = {
            train_months: evaluate(
                sales,
                entities,
                first,
                development_end,
                plan["validation"],
                (method,),
                train_months=train_months,
            )["scopes"][method]["pooled_prefix"][12]
            for train_months in plan["learning_curve_train_months"]
        }
        evidence = args.output / "validation.json"
        write_new(evidence, {"source": profile, "entities": len(entities), **result})
        write_new(
            selection_path,
            {
                **identity,
                "validation_sha256": digest(evidence),
                "cohort_sha256": cohort_hash(entities),
                "chosen": selection(result, plan),
            },
        )
        return
    locked = json.loads(selection_path.read_text(encoding="utf-8"))
    if any(locked[key] != value for key, value in identity.items()):
        raise ValueError("Data, prospective plan or scoring code changed after selection")
    if digest(args.output / "validation.json") != locked["validation_sha256"]:
        raise ValueError("The validation artifact changed after selection")
    methods = tuple(dict.fromkeys((plan["reference"], locked["chosen"])))
    claim = args.output / "test-opened.json"
    write_new(claim, {"selection_sha256": digest(selection_path), "test": plan["test"]})
    sales, profile = load_sales(args.source, first, test_end)
    entities = cohort(sales, plan["development"])
    if cohort_hash(entities) != locked["cohort_sha256"]:
        raise ValueError("Test cohort differs from the frozen development cohort")
    result = evaluate(sales, entities, first, validation_end, plan["test"], methods)
    write_new(
        args.output / "test.json",
        {"source": profile, "entities": len(entities), "chosen": locked["chosen"], **result},
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("select", "test"))
    for field in ("plan", "source", "output"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    here = Path(__file__)
    identity = {
        "plan_sha256": digest(args.plan),
        "source_sha256": digest(args.source),
        "implementation_sha256": {
            filename: digest(here.with_name(filename))
            for filename in (here.name, "baselines.py", "forecast_metrics.py", "model_series.py")
        },
    }
    run(args, plan, identity)


if __name__ == "__main__":
    main()
