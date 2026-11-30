"""Compare equal-history product diagnostics without opening Dominick's held-out year."""

import argparse
import csv
import io
import json
from collections import Counter, defaultdict
from datetime import timedelta
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from app.baselines import future_months
from app.dominicks_oatmeal_research import WEEK_ONE_END, cohort, months_between
from app.forecast_metrics import ForecastObservation, fixed_horizon_metrics
from app.model_series import load_snapshot
from app.order_dependence_research import load_components
from app.pooled_features import prepare_pooled_features


def dominicks_history(path, start, end):
    sales, quantity = defaultdict(Counter), defaultdict(Counter)
    observations = Counter()
    with ZipFile(path) as archive:
        (member,) = [name for name in archive.namelist() if name.lower().endswith(".csv")]
        with io.TextIOWrapper(archive.open(member), encoding="ascii", newline="") as stream:
            rows = csv.DictReader(stream)
            rows.fieldnames = [name.strip().lower() for name in rows.fieldnames]
            for row in rows:
                month = (WEEK_ONE_END + timedelta(weeks=int(row["week"]) - 1)).isoformat()[:7]
                if not start <= month <= end or row["ok"] != "1":
                    continue
                move, price, bundle = (float(row[column]) for column in ("move", "price", "qty"))
                if min(move, price, bundle) <= 0:
                    continue
                upc = row["upc"]
                sales[upc][month] += move * price / bundle
                quantity[upc][month] += move
                observations[upc, month] += 1
    return sales, quantity, observations


def metrics(truth, forecast):
    err = forecast - truth
    return {
        "wape": float(np.abs(err).sum() / truth.sum() * 100),
        "bias": float(err.sum() / truth.sum() * 100),
        "mae": float(np.abs(err).mean()),
        "rmse": float(np.sqrt(np.square(err).mean())),
    }


def cv(values):
    return values.std(axis=1) / np.maximum(1e-10, values.mean(axis=1))


def base_forecasts(history):
    seasonal = history[:, -12:]
    level = 0.5 * (np.median(seasonal, axis=1) + np.median(seasonal[:, -6:], axis=1))
    return seasonal, np.repeat(level[:, None], 12, axis=1)


def learn_transfer_weight(development):
    """Learn a dimensionless MAE blend wholly within the older source's development split."""
    ratios, weights = [], []
    for origin in range(12, development.shape[1] - 11):
        history = development[:, :origin]
        seasonal, level = base_forecasts(history)
        target = development[:, origin : origin + 12]
        difference = seasonal - level
        informative = difference != 0
        scale = np.maximum(1, history[:, -12:].mean(axis=1))[:, None]
        ratios.extend(((target - level)[informative] / difference[informative]).tolist())
        weights.extend((np.abs(difference) / scale)[informative].tolist())
    order = np.argsort(ratios)
    cdf = np.cumsum(np.array(weights)[order])
    return float(np.clip(ratios[order[np.searchsorted(cdf, cdf[-1] / 2)]], 0, 1))


def transfer_report(development, official, ids, fit, targets):
    training = np.array(
        [
            [
                official.series["product"][entity].get(month, 0) / 10000
                for month in months_between(fit["start"], fit["end"])
            ]
            for entity in ids
        ]
    )
    seasonal, level = base_forecasts(training)
    weight = learn_transfer_weight(development)
    report = {}
    for name, values in (
        ("seasonal_naive", seasonal),
        ("recent_median", level),
        ("equal_blend", 0.5 * (seasonal + level)),
        ("transfer_blend", weight * seasonal + (1 - weight) * level),
    ):
        report[name] = fixed_horizon_metrics(
            ForecastObservation(
                "old-dominicks-transfer",
                targets[0],
                "product",
                entity,
                fit["end"],
                month,
                step,
                official.series["product"][entity].get(month, 0) / 10000,
                float(values[i, step - 1]),
                "GBP",
            )
            for i, entity in enumerate(ids)
            for step, month in enumerate(targets, 1)
        )
    return {"learned_seasonal_weight": weight, "metrics": report}


def compare(revenue, quantity, activity, *, unit, grain):
    training, actual = revenue[:, :12], revenue[:, 12:18]
    train_qty = quantity[:, :12]
    prices = training / np.maximum(train_qty, 1e-10)
    variable_prices = []
    for values, amounts in zip(prices, train_qty, strict=True):
        sold = values[amounts > 0]
        variable_prices.append(sold.std() / sold.mean())
    life = (train_qty > 0).sum(axis=1)
    volatility = cv(train_qty)
    median = np.repeat(np.median(training, axis=1)[:, None], 6, axis=1)
    recent = np.repeat(np.median(training[:, -6:], axis=1)[:, None], 6, axis=1)
    blend = 0.5 * (median + recent)
    price = training.sum(axis=1) / train_qty.sum(axis=1)
    oracle = quantity[:, 12:18] * price[:, None]
    groups = {}
    for name, mask in (
        ("active_all_12", life == 12),
        ("active_6_to_11", life < 12),
    ):
        if mask.any():
            groups[name] = {
                "entities": int(mask.sum()),
                "actual_share": float(actual[mask].sum() / actual.sum()),
                "median_wape": metrics(actual[mask], blend[mask])["wape"]
                if actual[mask].sum()
                else None,
                "median_training_quantity_cv": float(np.median(volatility[mask])),
            }
    return {
        "currency": unit,
        "entities": len(revenue),
        "training_months": 12,
        "validation_steps": 6,
        "positive_training_activity_grain": grain,
        "median_activity_records_per_product_training_month": float(np.median(activity[:, :12])),
        "training_zero_month_fraction": float((train_qty == 0).mean()),
        "validation_zero_month_fraction": float((quantity[:, 12:18] == 0).mean()),
        "median_training_monthly_quantity": float(np.median(train_qty)),
        "median_training_quantity_cv": float(np.median(volatility)),
        "median_positive_month_weighted_unit_price_cv": float(np.median(variable_prices)),
        "zero_sales_entire_validation": int((actual.sum(axis=1) == 0).sum()),
        "same_models": {
            "seasonal_naive": metrics(actual, training[:, :6]),
            "trailing_median": metrics(actual, blend),
        },
        "future_quantity_oracle": metrics(actual, oracle),
        "training_activity_segments": groups,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("csv", "profile", "experiment", "dominicks", "dominicks_plan", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    experiment = json.loads(args.experiment.read_text(encoding="utf-8"))
    official = load_snapshot(args.csv, args.profile)
    ids = prepare_pooled_features(official, experiment, "product").eligible_entities
    fit, validation = experiment["development_fit"], experiment["validation"]
    months = months_between(fit["start"], validation["end"])
    panel = load_components(args.csv, {"product": ids}, months)["product"]
    archive = json.loads(args.dominicks_plan.read_text(encoding="utf-8"))
    dev = archive["development"]
    all_months = months_between(dev[0], archive["validation"][1])
    sales, quantity, activity = dominicks_history(args.dominicks, all_months[0], all_months[-1])
    eligible = cohort(sales, dev)
    development_months = months_between(*dev)
    # A source series can contribute only after it is known at each internal origin.
    source_development = np.array(
        [
            [values[month] for month in development_months]
            for values in sales.values()
            if any(month < development_months[12] for month in values)
        ]
    )
    start_at = all_months.index(dev[1]) - 11
    window = all_months[start_at : start_at + 18]
    result = {
        "classification": "seen_development_validation_only",
        "uci": compare(
            panel[..., 2] / 10000,
            panel[..., 1],
            panel[..., 0],
            unit="GBP",
            grain="distinct product invoices",
        ),
        "dominicks": compare(
            np.array([[sales[code][month] for month in window] for code in eligible]),
            np.array([[quantity[code][month] for month in window] for code in eligible]),
            np.array([[activity[code, month] for month in window] for code in eligible]),
            unit="USD",
            grain="positive UPC–store–week rows",
        ),
        "pre_1995_dimensionless_transfer": transfer_report(
            source_development, official, ids, fit, future_months(fit["end"], 12)
        ),
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
