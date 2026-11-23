"""Compare one-month recency models on the product and customer revenue cohorts."""

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import median

from app.backtest import complete_training_cohort
from app.backtest_features import origin_activity
from app.baselines import future_months
from app.daily_revenue_activity import load_daily_activity
from app.forecast_metrics import percentage_errors
from app.model_series import indexed_month, load_snapshot, month_index
from app.pooled_features import prepare_pooled_features
from app.revenue_exploration import SCOPES, summarize
from app.rolling_revenue import candidates, fit_scale

QUANTILES = (0.5, 0.65)
BENCHMARK = {"product": "half_mean_3", "customer": "median_12"}


def describe_history(history, month):
    trailing = history[-12:]
    scale = max(1, sum(trailing) / len(trailing))
    since_sale = next((i for i, value in enumerate(reversed(trailing)) if value), len(trailing))
    features = [math.log1p(scale / 10000), since_sale, len(trailing)]
    for window in (1, 2, 3, 6, 12):
        values = trailing[-window:]
        features.extend(
            (sum(values) / len(values) / scale, sum(v > 0 for v in values) / len(values))
        )
    features.extend((median(trailing) / scale, max(trailing) / scale))
    features.append(trailing[0] / scale if len(trailing) == 12 else math.nan)
    angle = (month_index(month) % 12) * math.tau / 12
    features.extend((math.sin(angle), math.cos(angle)))
    return features, scale


def describe_entity(history, month, activity):
    features, scale = describe_history(history, month)
    if activity is not None:
        origin = indexed_month(month_index(month) - 1)
        features.extend(origin_activity(activity, origin, scale))
    return features, scale


def training_rows(series, activity=None):
    rows = []
    for entity, values in series.items():
        months = sorted(values)
        history = []
        for month in months:
            if len(history) >= 6:
                daily = activity.get(entity, ([], [0])) if activity is not None else None
                features, scale = describe_entity(history, month, daily)
                rows.append((features, values[month] / scale, scale / 10000))
            history.append(values[month])
    return rows


def make_predictions(series, target_month, booster_factory=None, *, activity=None):
    if booster_factory is None:
        booster_factory = fit_quantiles
    matrix = training_rows(series, activity)
    prediction_inputs = [
        describe_entity(
            [values[key] for key in sorted(values)],
            target_month,
            activity.get(entity, ([], [0])) if activity is not None else None,
        )
        for entity, values in series.items()
    ]
    raw = booster_factory(matrix, [features for features, _ in prediction_inputs])
    return {
        quantile: [
            max(0, round(float(value) * scale))
            for value, (_, scale) in zip(values, prediction_inputs, strict=True)
        ]
        for quantile, values in raw.items()
    }


def fit_quantiles(rows, inputs):
    import numpy as np
    import xgboost as xgb

    features, labels, weights = zip(*rows, strict=True)
    fit = xgb.DMatrix(
        np.asarray(features, dtype=np.float32), label=labels, weight=weights, nthread=1
    )
    next_month = xgb.DMatrix(np.asarray(inputs, dtype=np.float32), nthread=1)
    output = {}
    for quantile in QUANTILES:
        model = xgb.train(
            {
                "objective": "reg:quantileerror",
                "quantile_alpha": quantile,
                "tree_method": "hist",
                "max_depth": 3,
                "eta": 0.05,
                "nthread": 1,
                "seed": 42,
            },
            fit,
            num_boost_round=80,
        )
        raw = model.predict(next_month)
        if not np.isfinite(raw).all():
            raise ValueError("Quantile predictions must be finite")
        output[quantile] = raw
    return output


def fit_hurdle(rows, inputs):
    import numpy as np
    import xgboost as xgb

    features, outcomes, weights = zip(*rows, strict=True)
    matrix = np.asarray(features, dtype=np.float32)
    labels = np.asarray(outcomes, dtype=np.float32)
    sample_weights = np.asarray(weights, dtype=np.float32)
    positive = labels > 0
    if not positive.any():
        return {
            name: [0] * len(inputs)
            for name in (
                "daily_hurdle",
                "daily_hurdle_gated",
                "daily_expected",
                "daily_expected_gated",
            )
        }
    next_month = xgb.DMatrix(np.asarray(inputs, dtype=np.float32), nthread=1)
    base = {"tree_method": "hist", "max_depth": 3, "eta": 0.05, "nthread": 1, "seed": 42}
    probabilities = np.ones(len(inputs))
    if not positive.all():
        occurrence = xgb.DMatrix(
            matrix, label=positive.astype(np.float32), weight=sample_weights, nthread=1
        )
        estimator = xgb.train(
            {**base, "objective": "binary:logistic"}, occurrence, num_boost_round=80
        )
        probabilities = estimator.predict(next_month)
    amounts = xgb.DMatrix(
        matrix[positive], label=labels[positive], weight=sample_weights[positive], nthread=1
    )
    estimator = xgb.train(
        {**base, "objective": "reg:quantileerror", "quantile_alpha": 0.5},
        amounts,
        num_boost_round=80,
    )
    forecasts = probabilities * np.maximum(0, estimator.predict(next_month))
    mean_estimator = xgb.train(
        {**base, "objective": "reg:squarederror"}, amounts, num_boost_round=80
    )
    expected = probabilities * np.maximum(0, mean_estimator.predict(next_month))
    if not np.isfinite(forecasts).all() or not np.isfinite(expected).all():
        raise ValueError("Hurdle predictions must be finite")
    return {
        "daily_hurdle": forecasts,
        "daily_hurdle_gated": np.where(probabilities >= 0.5, forecasts, 0),
        "daily_expected": expected,
        "daily_expected_gated": np.where(probabilities >= 0.5, expected, 0),
    }


def evaluate(snapshot, experiment, scope, activity=None):
    cohort = prepare_pooled_features(snapshot, experiment, scope)
    months = future_months(cohort.cutoff, 6)
    if not cohort.eligible_entities or not set(months) <= snapshot.complete - snapshot.partial:
        raise ValueError("Expected a nonempty cohort and a complete validation window")
    if (months[0], months[-1]) != (
        experiment["validation"]["start"],
        experiment["validation"]["end"],
    ):
        raise ValueError("Validation window does not follow the cohort cutoff")
    source = snapshot.series[scope]
    totals = defaultdict(lambda: defaultdict(list))
    for step, month in enumerate(months):
        origin = cohort.cutoff if step == 0 else months[step - 1]
        series = complete_training_cohort(
            snapshot, scope, cohort.eligible_entities, cohort.fit_start, origin
        )
        actuals = [source[entity].get(month, 0) for entity in series]
        stage = "selection" if step < 3 else "check"
        output = {
            f"xgb_q{quantile:g}": values
            for quantile, values in make_predictions(series, month).items()
        }
        if activity is not None:
            output.update(
                {
                    f"daily_xgb_q{quantile:g}": values
                    for quantile, values in make_predictions(
                        series, month, activity=activity
                    ).items()
                }
            )
            output.update(make_predictions(series, month, fit_hurdle, activity=activity))
        for name in ("seasonal_naive", BENCHMARK[scope]):
            output[name] = [candidates(values)[name] for values in series.values()]
        for name, values in output.items():
            totals[stage][name].extend(zip(actuals, values, strict=True))

    return score_periods(totals, scope)


def score_periods(totals, scope):
    scales = {}
    for method, selection_rows in list(totals["selection"].items()):
        name = f"{method}_calibrated"
        scale = fit_scale(selection_rows)
        scales[name] = scale
        for stage in ("selection", "check"):
            totals[stage][name] = [
                (actual, round(scale * forecast)) for actual, forecast in totals[stage][method]
            ]

    metrics = {}
    for stage, methods in totals.items():
        metrics[stage] = {}
        for name, rows in methods.items():
            actual = sum(a for a, _ in rows)
            scores = summarize(actual, sum(abs(a - p) for a, p in rows), len(rows))
            scores.update(
                percentage_errors(
                    actual, sum(abs(a - p) for a, p in rows), sum(p - a for a, p in rows)
                )
            )
            scores.pop("percentage_reason")
            metrics[stage][name] = scores
    chosen = min(
        totals["selection"],
        key=lambda name: sum(abs(a - p) for a, p in totals["selection"][name]),
    )
    result = {"selected": chosen, "benchmark": BENCHMARK[scope], "scales": scales, **metrics}
    if "daily_expected" in totals["check"]:
        result["expected_value_threshold_effect"] = {
            stage: (
                sum(p for _, p in methods["daily_expected"])
                - sum(p for _, p in methods["daily_expected_gated"])
            )
            / 10_000
            for stage, methods in totals.items()
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("csv", "profile", "experiment", "output"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    config = json.loads(args.experiment.read_text(encoding="utf-8-sig"))
    snapshot = load_snapshot(args.csv, args.profile, through=config["validation"]["end"])
    entities = {
        scope: set(prepare_pooled_features(snapshot, config, scope).eligible_entities)
        for scope in SCOPES
    }
    activity = load_daily_activity(args.csv, entities, config["validation"]["end"])
    report = {scope: evaluate(snapshot, config, scope, activity[scope]) for scope in SCOPES}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for scope, result in report.items():
        print(
            scope,
            result["selected"],
            {
                method: round(scores["wape_percent"], 2)
                for method, scores in result["check"].items()
                if scores["wape_percent"] is not None
            },
        )


if __name__ == "__main__":
    main()
