"""Paired direct and recursive feature experiments with pluggable estimators."""

from collections import defaultdict

from app.backtest import complete_training_cohort, fixed_origin_rows
from app.backtest_features import monthly_features
from app.baselines import Baseline
from app.forecast_metrics import compare
from app.model_series import indexed_month, month_index

FEATURE_GROUPS = {
    "lags": ("lag_",),
    "levels": ("mean_", "median_"),
    "dispersion": ("std_",),
    "intermittency": ("zero_share_", "months_since_sale"),
}


def without_group(features, group):
    if group is None:
        return features
    prefixes = FEATURE_GROUPS[group]
    return {name: value for name, value in features.items() if not name.startswith(prefixes)}


def direct_rows(training, cutoff, horizon, *, omit=None):
    end = month_index(cutoff)
    rows = []
    for series in training.values():
        for target in sorted(series):
            target_index = month_index(target)
            if target_index > end:
                break
            feature_month = indexed_month(target_index - horizon + 1)
            features = monthly_features(series, feature_month)
            if features is not None:
                rows.append((without_group(features, omit), series[target]))
    return rows


def fit_strategies(training, cutoff, horizon, fit, *, minimum_rows=20, omit=None):
    """Fit identical feature recipes per horizon or recursively for one step."""
    if not 1 <= horizon <= 12 or minimum_rows < 1:
        raise ValueError("Expected 1–12 forecast months and positive training minimum")
    origin_index = month_index(cutoff)
    histories = {
        entity: {month: amount for month, amount in series.items() if month <= cutoff}
        for entity, series in training.items()
    }
    inputs = {
        entity: monthly_features(history, indexed_month(origin_index + 1))
        for entity, history in histories.items()
    }
    if not inputs or any(features is None for features in inputs.values()):
        raise ValueError("Every forecast series requires twelve consecutive origin months")

    rows = {step: direct_rows(histories, cutoff, step, omit=omit) for step in range(1, horizon + 1)}
    sizes = {step: len(samples) for step, samples in rows.items()}
    if sizes[1] < minimum_rows:
        return {"training_rows": sizes, "reason": "InsufficientTraining", "predictions": {}}

    def predict_many(model, features):
        prepared = [without_group(row, omit) for row in features]
        batch = getattr(model, "predict_many", None)
        values = batch(prepared) if batch is not None else map(model, prepared)
        return [max(0, round(value)) for value in values]

    first = fit(rows[1])
    recursive = defaultdict(list)
    for step in range(1, horizon + 1):
        target = indexed_month(origin_index + step)
        values = predict_many(
            first, [monthly_features(history, target) for history in histories.values()]
        )
        for (entity, history), value in zip(histories.items(), values, strict=True):
            history[target] = value
            recursive[entity].append(value)
    predictions = {"recursive": dict(recursive)}
    reason = "InsufficientDirectTraining"
    if all(size >= minimum_rows for size in sizes.values()):
        predictors = [first, *(fit(rows[step]) for step in range(2, horizon + 1))]
        direct = [predict_many(model, inputs.values()) for model in predictors]
        predictions["direct"] = dict(zip(inputs, map(list, zip(*direct, strict=True)), strict=True))
        reason = None
    return {"training_rows": sizes, "reason": reason, "predictions": predictions}


def compare_strategies(
    snapshot, scope, entities, fit_window, scoring, fit_estimator, *, experiment_id
):
    """Score reference, strategies and one-group omissions on identical windows."""
    entities = tuple(entities)
    if not entities:
        raise ValueError("Expected a nonempty cohort")
    cohort = complete_training_cohort(
        snapshot, scope, entities, fit_window["start"], fit_window["end"]
    )
    runs = {
        group: fit_strategies(
            cohort, fit_window["end"], scoring["horizon"], fit_estimator, omit=group
        )
        for group in (None, *FEATURE_GROUPS)
    }
    forecasts = {
        entity: {
            "seasonal_naive": Baseline.fit("seasonal_naive", history).forecast(scoring["horizon"]),
            **{
                f"{strategy}/{group or 'all'}": predicted[entity]
                for group, result in runs.items()
                for strategy, predicted in result["predictions"].items()
            },
        }
        for entity, history in cohort.items()
    }
    ordered = iter(forecasts.values())
    rows = fixed_origin_rows(
        snapshot,
        scope,
        entities,
        fit_window,
        scoring,
        lambda _training, _horizon: next(ordered),
        experiment_id=experiment_id,
    )
    return {
        "comparisons": {
            method: compare(rows["seasonal_naive"], values) for method, values in rows.items()
        },
        "training": {
            group or "all": {"rows": result["training_rows"], "reason": result["reason"]}
            for group, result in runs.items()
        },
    }
