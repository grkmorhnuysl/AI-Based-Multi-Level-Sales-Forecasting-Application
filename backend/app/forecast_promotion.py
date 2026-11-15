"""Compare fixed-origin baselines on separate selection and scoring periods."""

import argparse
import json
from pathlib import Path

from app.baselines import Baseline, future_months, metrics
from app.median_model import MEDIAN_12, fit_median
from app.model_series import covered_series, load_snapshot, month_index
from app.pooled_features import prepare_pooled_features

REFERENCE = "seasonal_naive"
CANDIDATES = (REFERENCE, MEDIAN_12, "half_seasonal_median", "quarter_seasonal_median")


def predict_candidates(training, horizon):
    seasonal = Baseline.fit(REFERENCE, training).forecast(horizon)
    level = fit_median(training).tail[0]
    return {
        REFERENCE: seasonal,
        MEDIAN_12: [level] * horizon,
        "half_seasonal_median": [round((value + level) / 2) for value in seasonal],
        "quarter_seasonal_median": [round((value + 3 * level) / 4) for value in seasonal],
    }


def score_partition(snapshot, scope, entities, fit, scoring, methods):
    months = future_months(fit["end"], scoring["horizon"])
    if (
        not months
        or (months[0], months[-1]) != (scoring["start"], scoring["end"])
        or not set(months) <= snapshot.complete
    ):
        raise ValueError("Expected a complete scoring window immediately after fit")
    actuals = []
    forecasts = {method: [] for method in methods}
    expected_months = month_index(fit["end"]) - month_index(fit["start"]) + 1
    for entity in entities:
        source = snapshot.series[scope][entity]
        training = covered_series(source, snapshot.complete, fit["start"], fit["end"])
        if len(training) != expected_months:
            raise ValueError("Incomplete training window for a frozen cohort member")
        actuals.extend(source.get(month, 0) for month in months)
        predicted = predict_candidates(training, len(months))
        for method in methods:
            forecasts[method].extend(predicted[method])
    volume = sum(actuals)
    results = {}
    for method, predicted in forecasts.items():
        result = metrics(actuals, predicted)
        absolute_error = sum(abs(a - p) for a, p in zip(actuals, predicted, strict=True))
        result["wape_percent"] = 100 * absolute_error / volume if volume else None
        result["bias_percent"] = 100 * (sum(predicted) - volume) / volume if volume else None
        results[method] = result
    return results


def passes_gate(reference, candidate, policy):
    mae = reference["mae_gbp"]
    return (
        mae > 0
        and (mae - candidate["mae_gbp"]) / mae >= policy["minimum_relative_mae_improvement"]
        and (not policy["require_rmse_no_worse"] or candidate["rmse_gbp"] <= reference["rmse_gbp"])
    )


def evaluate_scope(snapshot, experiment, scope):
    entities = prepare_pooled_features(snapshot, experiment, scope).eligible_entities
    if not entities:
        raise ValueError(f"No eligible series for {scope}")
    if experiment["validation"]["end"] >= experiment["test"]["start"]:
        raise ValueError("Validation and test must not overlap")
    if experiment["test_fit"]["end"] != experiment["validation"]["end"]:
        raise ValueError("Test fit must end at the validation cutoff")
    policy = experiment["selection"]
    validation = score_partition(
        snapshot,
        scope,
        entities,
        experiment["development_fit"],
        experiment["validation"],
        CANDIDATES,
    )
    eligible = [
        method
        for method in CANDIDATES[1:]
        if passes_gate(validation[REFERENCE], validation[method], policy)
    ]
    selected = min(eligible, key=lambda method: validation[method]["mae_gbp"], default=REFERENCE)
    methods = tuple(dict.fromkeys((REFERENCE, selected)))
    test = score_partition(
        snapshot,
        scope,
        entities,
        experiment["test_fit"],
        experiment["test"],
        methods,
    )
    return {
        "cohort_size": len(entities),
        "selected_on_validation": selected,
        "validation": validation,
        "test": test,
        "test_passed_relative_gate": selected != REFERENCE
        and passes_gate(test[REFERENCE], test[selected], policy),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("profile", type=Path)
    parser.add_argument("experiment", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    experiment = json.loads(args.experiment.read_bytes())
    profile = json.loads(args.profile.read_bytes())
    snapshot = load_snapshot(args.csv, args.profile, through=experiment["test"]["end"])
    report = {
        "canonical_sha256": profile["canonical_sha256"],
        "validation_window": experiment["validation"],
        "test_window": experiment["test"],
        "minimum_relative_mae_improvement": experiment["selection"][
            "minimum_relative_mae_improvement"
        ],
        "require_rmse_no_worse": experiment["selection"]["require_rmse_no_worse"],
        "scopes": {
            scope: evaluate_scope(snapshot, experiment, scope) for scope in ("product", "customer")
        },
    }
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
