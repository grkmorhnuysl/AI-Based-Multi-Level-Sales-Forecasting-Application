"""Compare fixed-origin monthly baselines within the original validation window."""

import argparse
import json
from pathlib import Path
from statistics import median

from app.baselines import Baseline, future_months, metrics
from app.model_series import covered_series, load_snapshot
from app.pooled_features import prepare_pooled_features


def evaluate_scope(snapshot, experiment, scope):
    fit = experiment["development_fit"]
    cutoff = fit["end"]
    validation = experiment["validation"]
    months = future_months(cutoff, validation["horizon"])
    if (
        len(months) != 6
        or (months[0], months[-1]) != (validation["start"], validation["end"])
        or any(month not in snapshot.complete for month in months)
    ):
        raise ValueError("Expected six consecutive complete validation months")
    entities = (
        ("company",)
        if scope == "company"
        else (prepare_pooled_features(snapshot, experiment, scope).eligible_entities)
    )
    actuals = []
    candidates = {name: [] for name in ("seasonal_naive", "annual_median", "half_seasonal_median")}
    for entity in entities:
        observations = snapshot.series[scope][entity]
        training = covered_series(observations, snapshot.complete, fit["start"], cutoff)
        seasonal = Baseline.fit("seasonal_naive", training).forecast(len(months))
        level = round(median(training.values()))
        actuals.extend(observations.get(month, 0) for month in months)
        candidates["seasonal_naive"].extend(seasonal)
        candidates["annual_median"].extend([level] * len(months))
        candidates["half_seasonal_median"].extend(round((value + level) / 2) for value in seasonal)

    selection_positions = [index for index in range(len(actuals)) if index % len(months) < 3]
    control_positions = [index for index in range(len(actuals)) if index % len(months) >= 3]

    def measure(predictions, positions):
        observed = [actuals[index] for index in positions]
        forecast = [predictions[index] for index in positions]
        total = sum(observed)
        result = metrics(observed, forecast)
        absolute_error = sum(
            abs(actual - predicted) for actual, predicted in zip(observed, forecast, strict=True)
        )
        result["wape_percent"] = 100 * absolute_error / total if total else None
        return result

    selection = {
        name: measure(predictions, selection_positions) for name, predictions in candidates.items()
    }
    selected = min(selection, key=lambda name: selection[name]["mae_gbp"])
    return {
        "cohort_size": len(entities),
        "fit_end": cutoff,
        "selection_months": months[:3],
        "control_months": months[3:],
        "selection": selection,
        "selected": selected,
        "control": {
            name: measure(candidates[name], control_positions)
            for name in dict.fromkeys(("seasonal_naive", selected))
        },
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
    snapshot = load_snapshot(args.csv, args.profile, through=experiment["validation"]["end"])
    report = {
        "canonical_sha256": profile["canonical_sha256"],
        "experiment_version": experiment["version"],
        "scopes": {
            scope: evaluate_scope(snapshot, experiment, scope)
            for scope in ("company", *experiment["pooled_xgboost"]["scopes"])
        },
    }
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
