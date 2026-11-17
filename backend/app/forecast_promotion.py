"""Compare fixed-origin baselines on separate selection and scoring periods."""

import argparse
import hashlib
import json
import math
from pathlib import Path

from app.baselines import Baseline, future_months
from app.forecast_metrics import ForecastObservation, summarize
from app.median_model import MEDIAN_12, fit_median
from app.model_series import covered_series, indexed_month, load_snapshot, month_index
from app.pooled_features import prepare_pooled_features

REFERENCE = "seasonal_naive"
CANDIDATES = (REFERENCE, MEDIAN_12, "half_seasonal_median", "quarter_seasonal_median")


def annual_experiment(experiment, start):
    origin = month_index(start)
    if indexed_month(origin) != start or not start.endswith("-12"):
        raise ValueError("Annual training must start in YYYY-12")
    months = [indexed_month(origin + offset) for offset in range(36)]
    return {
        **experiment,
        "development_fit": {"start": months[0], "end": months[11]},
        "eligibility": {**experiment["eligibility"], "cohort_cutoff": months[11]},
        "validation": {"start": months[12], "end": months[23], "horizon": 12},
        "test_fit": {"start": months[0], "end": months[23]},
        "test": {"start": months[24], "end": months[35], "horizon": 12},
    }


def annual_acceptance(result, max_wape, max_absolute_bias):
    selected = result["test"][result["selected_on_validation"]]
    wape, bias = selected["wape_percent"], selected["bias_percent"]
    if max_wape is None or max_absolute_bias is None:
        return "missing_business_thresholds"
    if wape is None or bias is None:
        return "undefined_percentage_error"
    passed = wape <= max_wape and abs(bias) <= max_absolute_bias
    return "passed" if passed else "failed"


def percent(value):
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise argparse.ArgumentTypeError("Expected a finite nonnegative percentage")
    return number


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
    observation_keys = []
    forecasts = {method: [] for method in methods}
    expected_months = month_index(fit["end"]) - month_index(fit["start"]) + 1
    for entity in entities:
        source = snapshot.series[scope][entity]
        training = covered_series(source, snapshot.complete, fit["start"], fit["end"])
        if len(training) != expected_months:
            raise ValueError("Incomplete training window for a frozen cohort member")
        actuals.extend(source.get(month, 0) for month in months)
        observation_keys.extend((entity, month, step) for step, month in enumerate(months, start=1))
        predicted = predict_candidates(training, len(months))
        for method in methods:
            forecasts[method].extend(predicted[method])
    results = {}
    for method, predicted in forecasts.items():
        measured = summarize(
            ForecastObservation(
                "revenue-comparison",
                scoring["start"],
                scope,
                entity,
                fit["end"],
                month,
                step,
                actual / 10_000,
                forecast / 10_000,
                "GBP",
            )
            for (entity, month, step), actual, forecast in zip(
                observation_keys, actuals, predicted, strict=True
            )
        )
        results[method] = {
            "observations": measured["observations"],
            "zero_actuals": measured["zero_actuals"],
            "mae_gbp": measured["mae"],
            "rmse_gbp": measured["rmse"],
            "mape_percent": measured["mape_percent"],
            "mape_reason": measured["mape_reason"],
            "wape_percent": measured["wape_percent"],
            "bias_percent": measured["bias_percent"],
        }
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
    parser.add_argument("--annual-start", help="Start of the first fiscal year, YYYY-12")
    parser.add_argument("--scope", choices=("product", "customer"), action="append")
    parser.add_argument("--max-wape", type=percent)
    parser.add_argument("--max-absolute-bias", type=percent)
    args = parser.parse_args()
    experiment = json.loads(args.experiment.read_bytes())
    profile = json.loads(args.profile.read_bytes())
    if args.annual_start:
        try:
            experiment = annual_experiment(experiment, args.annual_start)
            start = month_index(args.annual_start)
            required = {indexed_month(start + offset) for offset in range(36)}
            complete = set(profile["coverage"]["complete_months"])
            if not required <= complete:
                missing = len(required - complete)
                raise ValueError(
                    f"Annual scoring needs 36 consecutive complete months. Missing: {missing}"
                )
        except ValueError as error:
            parser.error(str(error))
    elif args.max_wape is not None or args.max_absolute_bias is not None:
        parser.error("Annual acceptance thresholds require --annual-start")
    snapshot = load_snapshot(args.csv, args.profile, through=experiment["test"]["end"])
    scopes = args.scope or ("product", "customer")
    report = {
        "canonical_sha256": profile["canonical_sha256"],
        "validation_window": experiment["validation"],
        "test_window": experiment["test"],
        "minimum_relative_mae_improvement": experiment["selection"][
            "minimum_relative_mae_improvement"
        ],
        "require_rmse_no_worse": experiment["selection"]["require_rmse_no_worse"],
        "scopes": {scope: evaluate_scope(snapshot, experiment, scope) for scope in scopes},
    }
    if args.annual_start:
        report.update(
            development_fit=experiment["development_fit"],
            test_fit=experiment["test_fit"],
            profile_sha256=hashlib.sha256(args.profile.read_bytes()).hexdigest(),
            experiment_sha256=hashlib.sha256(args.experiment.read_bytes()).hexdigest(),
            max_wape_percent=args.max_wape,
            max_absolute_bias_percent=args.max_absolute_bias,
        )
        for result in report["scopes"].values():
            result["annual_acceptance"] = annual_acceptance(
                result, args.max_wape, args.max_absolute_bias
            )
            result["annual_promotion_passed"] = (
                result["test_passed_relative_gate"] and result["annual_acceptance"] == "passed"
            )
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
