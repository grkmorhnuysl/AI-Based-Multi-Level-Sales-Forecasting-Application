"""Reproduce development-only comparisons on the seen Online Retail II periods."""

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from math import expm1, log1p
from pathlib import Path
from statistics import median
from time import perf_counter

from app.backtest import complete_training_cohort
from app.backtest_diagnostics import error_concentration
from app.backtest_intervals import evaluate_intervals
from app.backtest_strategies import compare_strategies, direct_rows
from app.canonical_csv import money_units
from app.forecast_metrics import compare
from app.forecast_promotion import CANDIDATES
from app.model_series import load_snapshot
from app.pooled_features import prepare_pooled_features
from app.sealed_backtest import _rows
from app.simple_backtest import select_validation_method


def fit_booster(rows, *, logarithmic=False):
    import numpy as np
    import xgboost as xgb

    features = tuple(rows[0][0])

    def encode(row):
        return [
            row[name]
            if name.startswith("zero_share") or name == "months_since_sale"
            else row[name] / 10_000
            for name in features
        ]

    x = np.asarray([encode(row) for row, _ in rows])
    y = [log1p(target / 10_000) if logarithmic else target / 10_000 for _, target in rows]
    model = xgb.train(
        {
            "objective": "reg:squarederror",
            "max_depth": 3,
            "eta": 0.08,
            "nthread": 1,
            "seed": 42,
            "tree_method": "hist",
        },
        xgb.DMatrix(x, label=y, nthread=1),
        num_boost_round=32,
    )

    def predict_many(rows):
        values = model.inplace_predict(np.asarray([encode(row) for row in rows]))
        return [(expm1(float(value)) if logarithmic else float(value)) * 10_000 for value in values]

    def predict(row):
        return predict_many([row])[0]

    predict.predict_many = predict_many
    return predict


def diagnose(csv_path, history, rows):
    largest = error_concentration(rows, limit=5)
    entities = {row["entity"] for row in largest}
    invoices = defaultdict(Counter)
    prices = defaultdict(list)
    with csv_path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            entity, month = row["product_id"], row["sale_date"][:7]
            if entity in entities and "2010-12" <= month <= "2011-11":
                invoices[entity, month][row["invoice_no"]] += money_units(row["revenue"])
                prices[entity, month].append(money_units(row["unit_price"]) / 10_000)
    report = []
    for row in largest:
        entity, month = row["entity"], row["target_month"]
        amounts = invoices[entity, month]
        previous = [
            value
            for (product, period), values in prices.items()
            if product == entity and period < month
            for value in values
        ]
        current = prices[entity, month]
        past_active = sum(value > 0 for period, value in history[entity].items() if period < month)
        report.append(
            {
                **{key: value for key, value in row.items() if key != "entity"},
                "top_invoice_share_percent": 100 * max(amounts.values()) / sum(amounts.values())
                if amounts
                else None,
                "earlier_active_months": past_active,
                "prior_line_median_price_gbp": median(previous) if previous else None,
                "current_line_median_price_gbp": median(current) if current else None,
            }
        )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("csv", "profile", "v1", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    start = perf_counter()
    snapshot = load_snapshot(args.csv, args.profile)
    config = json.loads(args.v1.read_bytes())
    scope = "product"
    cohort = prepare_pooled_features(snapshot, config, scope).eligible_entities
    manifest = {"entities": cohort}
    experiment = {
        "experiment_id": "uci-seen-research",
        "scope": scope,
        "horizon": 1,
        "windows": {"train": config["development_fit"]},
        "origins": {
            "validation": ["2010-11", "2010-12", *(f"2011-{i:02}" for i in range(1, 5))],
            "check": [f"2011-{i:02}" for i in range(5, 11)],
        },
    }
    validation = _rows(snapshot, manifest, experiment, "validation", CANDIDATES)
    scoring = _rows(snapshot, manifest, experiment, "check", CANDIDATES)
    scores = {
        method: {"comparison": compare(validation["seasonal_naive"], values)}
        for method, values in validation.items()
    }
    decision = select_validation_method(
        scores,
        incumbent="seasonal_naive",
        min_mae_gain=0.05,
        max_wape=25,
        max_absolute_bias=5,
    )
    selected = decision["selected"]
    fit = {"start": "2009-12", "end": "2011-05"}
    horizon = {"start": "2011-06", "end": "2011-11", "horizon": 6}
    strategies = {
        name: compare_strategies(
            snapshot, scope, cohort, fit, horizon, estimator, experiment_id="uci-seen-research"
        )
        for name, estimator in (
            ("raw", fit_booster),
            ("log1p", lambda rows: fit_booster(rows, logarithmic=True)),
        )
    }
    training = complete_training_cohort(snapshot, scope, cohort, fit["start"], fit["end"])
    direct_12_rows = len(direct_rows(training, fit["end"], 12))
    import xgboost

    report = {
        "direct_12_training_rows": direct_12_rows,
        "canonical_sha256": json.loads(args.profile.read_bytes().decode("utf-8-sig"))[
            "canonical_sha256"
        ],
        "xgboost": xgboost.__version__,
        "seed": 42,
        "config_sha256": hashlib.sha256(args.v1.read_bytes()).hexdigest(),
        "classification": "seen_historical_exploration",
        "profile_sha256": hashlib.sha256(args.profile.read_bytes()).hexdigest(),
        "validation": scores,
        "decision": decision,
        "historical_check": compare(scoring["seasonal_naive"], scoring[selected]),
        "intervals": evaluate_intervals([validation[selected]], scoring[selected]),
        "largest_errors": diagnose(args.csv, snapshot.series[scope], scoring[selected]),
        "strategies": strategies,
        "seconds": perf_counter() - start,
    }
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2, allow_nan=False)
        output.write("\n")


if __name__ == "__main__":
    main()
