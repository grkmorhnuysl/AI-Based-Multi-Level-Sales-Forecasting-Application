"""Compare intermittent-sales and pooled absolute-error forecasts at a fixed origin."""

import argparse
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import xgboost as xgb

from app.backtest import complete_training_cohort, fixed_origin_rows
from app.baselines import future_months
from app.fixed_horizon_revenue import ACTIVITY_SEASONAL, HORIZONS, activity_predictions
from app.forecast_metrics import fixed_horizon_metrics, summarize
from app.model_series import load_snapshot, month_index
from app.pooled_features import prepare_pooled_features
from app.revenue_exploration import predict as predict_simple

MINIMUM_PREFIX = 3
MODEL_NAMES = ("pooled_conditional_median", "pooled_log_target")
SCOPES = ("product", "customer")


def monthly_matrix(snapshot, scope, fit):
    """Create the training panel from complete months and pre-cutoff entity IDs only."""
    months = (
        fit["start"],
        *future_months(fit["start"], month_index(fit["end"]) - month_index(fit["start"])),
    )
    if not set(months) <= snapshot.complete - snapshot.partial:
        raise ValueError("Pooled fitting requires consecutive complete months")
    series = snapshot.series[scope]
    seen = sorted(
        entity for entity, values in series.items() if any(values.get(month, 0) for month in months)
    )
    panel = np.array(
        [[series[entity].get(month, 0) / 10000 for month in months] for entity in seen]
    )
    if panel.size == 0 or len(months) <= MINIMUM_PREFIX:
        raise ValueError("No eligible pooled training observations")
    return tuple(seen), panel


def history_features(history):
    occurred = history > 0
    positions = np.arange(history.shape[1])
    recency = history.shape[1] - 1 - np.where(occurred, positions, -1).max(axis=1)
    span = history.shape[1] - np.argmax(occurred, axis=1)
    active_count = occurred.sum(axis=1)
    average = history.sum(axis=1) / np.maximum(1, active_count)
    scale = np.maximum(1, average)
    last = history[:, -3:]
    recent = history[:, -6:]
    inputs = np.column_stack(
        (
            np.log1p(scale),
            np.log1p(recency),
            active_count / span,
            last / scale[:, None],
            (last > 0).mean(axis=1),
            recent.mean(axis=1) / scale,
            (recent > 0).mean(axis=1),
            np.sqrt(recent.var(axis=1)) / scale,
            history.max(axis=1) / scale,
        )
    )
    return inputs, scale


def with_lead(features, lead):
    return np.column_stack((features, np.full(len(features), np.log1p(lead))))


def direct_training_rows(panel, *, extra_features=None):
    features, labels, scales = [], [], []
    for cutoff in range(MINIMUM_PREFIX, panel.shape[1]):
        seen = (panel[:, :cutoff] > 0).sum(axis=1) >= 2
        if not seen.any():
            continue
        inputs, scale = history_features(panel[seen, :cutoff])
        if extra_features is not None:
            inputs = np.column_stack((inputs, extra_features(seen, cutoff)))
        for target in range(cutoff, panel.shape[1]):
            features.append(with_lead(inputs, target - cutoff + 1))
            labels.append(panel[seen, target] / scale)
            scales.append(scale)
    if not features:
        raise ValueError("No series has two positive months before a training target")
    return np.concatenate(features), np.concatenate(labels), np.concatenate(scales)


def pooled_forecasts(panel, cohort, horizon):
    inputs, labels, scale = direct_training_rows(panel)
    history, cohort_scale = history_features(cohort)
    max_lead = panel.shape[1] - MINIMUM_PREFIX
    prediction_inputs = np.vstack(
        [with_lead(history, min(lead, max_lead)) for lead in range(1, horizon + 1)]
    )
    options = {"tree_method": "hist", "max_depth": 3, "eta": 0.05, "nthread": 2, "seed": 42}
    predictions = {}
    for name, objective, target in (
        (MODEL_NAMES[0], {"objective": "reg:quantileerror", "quantile_alpha": 0.5}, labels),
        (MODEL_NAMES[1], {"objective": "reg:squarederror"}, np.log1p(labels)),
    ):
        data = xgb.DMatrix(inputs, label=target, weight=np.sqrt(scale), nthread=2)
        model = xgb.train({**options, **objective}, data, num_boost_round=120)
        forecast = model.inplace_predict(prediction_inputs).reshape(horizon, len(cohort)).T
        if name == MODEL_NAMES[1]:
            forecast = np.expm1(forecast)
        predictions[name] = np.maximum(forecast, 0) * cohort_scale[:, None]
    return predictions, {"rows": len(labels), "series": len(panel), "maximum_direct_lead": max_lead}


def shared_season_forecast(cohort, horizon):
    """Estimate a shared seasonal shape from recent-year sales of regular series."""
    last_year = cohort[:, -12:]
    regular = last_year[(last_year > 0).sum(axis=1) >= 10]
    if not len(regular):
        return None
    relative = regular / regular.mean(axis=1, keepdims=True)
    seasonal = np.median(relative, axis=0)
    # Shrink the calendar effect toward a flat year when only one cycle is comparable.
    seasonal = 0.5 + 0.5 * seasonal / seasonal.mean()
    adjusted = last_year / seasonal
    typical = np.median(adjusted, axis=1)
    return typical[:, None] * seasonal[np.arange(horizon) % 12]


def evaluate(snapshot, experiment, *, sdd_test_origin=False, detailed=False):
    fit = experiment["test_fit"] if sdd_test_origin else experiment["development_fit"]
    horizons = (experiment["test"]["horizon"],) if sdd_test_origin else HORIZONS
    targets = future_months(fit["end"], max(horizons))
    scoring = {"start": targets[0], "end": targets[-1], "horizon": len(targets)}
    results = {}
    for scope in SCOPES:
        entities = prepare_pooled_features(snapshot, experiment, scope).eligible_entities
        training = complete_training_cohort(snapshot, scope, entities, fit["start"], fit["end"])
        if not training:
            raise ValueError(f"No eligible series for {scope}")
        _, panel = monthly_matrix(snapshot, scope, fit)
        cohort = np.array(
            [[amount / 10000 for amount in series.values()] for series in training.values()]
        )
        candidates, train_description = pooled_forecasts(panel, cohort, len(targets))
        templates = fixed_origin_rows(
            snapshot,
            scope,
            entities,
            fit,
            scoring,
            activity_predictions,
            experiment_id="pooled-absolute-fixed-origin-revenue",
        )
        reference = templates[ACTIVITY_SEASONAL]
        previous = np.array([r.prediction for r in reference]).reshape(len(cohort), len(targets))
        candidates["tsb"] = (
            np.array([predict_simple("tsb", series, len(targets)) for series in training.values()])
            / 10000
        )
        shared_season = shared_season_forecast(cohort, len(targets))
        if shared_season is not None:
            candidates["shared_season"] = shared_season
        candidates["quarter_median_blend"] = 0.75 * previous + 0.25 * candidates[MODEL_NAMES[0]]
        for method, matrix in candidates.items():
            templates[method] = [
                replace(row, prediction=float(value))
                for row, value in zip(reference, matrix.ravel(), strict=True)
            ]
        results[scope] = {
            "training": train_description,
            "methods": {
                method: {h: summarize(row for row in rows if row.horizon <= h) for h in horizons}
                for method, rows in templates.items()
            },
        }
        if detailed:
            results[scope]["horizons"] = {
                method: fixed_horizon_metrics(rows) for method, rows in templates.items()
            }
    return {
        "classification": "seen_historical_exploration",
        "mode": "fixed_origin",
        "fit": fit,
        "scoring": {h: {"start": targets[0], "end": targets[h - 1]} for h in horizons},
        "scopes": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("csv", "profile", "experiment", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument(
        "--sdd-test-origin", action="store_true", help="Revisit the already-seen V1 test origin"
    )
    parser.add_argument("--all-horizons", action="store_true")
    args = parser.parse_args()
    snapshot = load_snapshot(args.csv, args.profile)
    experiment = json.loads(args.experiment.read_text(encoding="utf-8-sig"))
    report = evaluate(
        snapshot, experiment, sdd_test_origin=args.sdd_test_origin, detailed=args.all_horizons
    )
    with args.output.open("x", encoding="utf-8", newline="\n") as output:
        output.write(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
