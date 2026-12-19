# forecast_jobs için klasik referans karşılaştırması. AutoML aday sıralamasından ayrı yürür.
"""Evaluate revenue baselines by explicit experiment stage."""

import argparse
import json
from pathlib import Path

from app.baselines import ALGORITHMS, Baseline, future_months, metrics
from app.median_model import MEDIAN_12, fit_median
from app.model_series import Snapshot, covered_series, load_snapshot

PARTITIONS = {"validation": "development_fit", "test": "test_fit"}


def evaluate(
    snapshot: Snapshot,
    experiment: dict,
    partition: str,
    algorithms=ALGORITHMS,
    *,
    scope: str = "company",
    entity_id: str | None = None,
) -> dict:
    observed = snapshot.series[scope][entity_id if entity_id is not None else "company"]
    fit = experiment[PARTITIONS[partition]]
    scoring = experiment[partition]
    training = covered_series(observed, snapshot.complete, fit["start"], fit["end"])
    targets = covered_series(observed, snapshot.complete, scoring["start"], scoring["end"])
    months = future_months(fit["end"], scoring["horizon"])
    if not months or months[0] != scoring["start"] or months[-1] != scoring["end"]:
        raise ValueError("Scoring window must follow fit and match the declared horizon")
    if any(month not in targets for month in months):
        raise ValueError("Scoring requires the entire complete-month window")
    if not training or max(training) != fit["end"]:
        raise ValueError("Complete-month training series does not reach the fit boundary")
    results = {}
    for algorithm in algorithms:
        model = (
            fit_median(training) if algorithm == MEDIAN_12 else Baseline.fit(algorithm, training)
        )
        predicted = model.forecast(len(months))
        records = [
            {
                "entity_id": entity_id,
                "target_month": month,
                "origin": fit["end"],
                "horizon": step,
                "partition": partition,
                "prediction_units": value,
                "actual_units": targets[month],
            }
            for step, (month, value) in enumerate(zip(months, predicted, strict=True), start=1)
        ]
        results[algorithm] = {
            "metrics": metrics(
                [record["actual_units"] for record in records],
                [record["prediction_units"] for record in records],
            ),
            "predictions": records,
        }
    return {"partition": partition, "fit": fit, "results": results}


def choose_baseline(validation: dict) -> str:
    if validation["partition"] != "validation":
        raise ValueError("Baseline selection requires validation predictions")

    def absolute_error(name):
        rows = validation["results"][name]["predictions"]
        return sum(abs(row["actual_units"] - row["prediction_units"]) for row in rows)

    # Validation compares algorithms on identical months, so minimizing sum equals minimizing MAE.
    return min(ALGORITHMS, key=lambda name: (absolute_error(name), name != "seasonal_naive"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("validation", "test", "demo-refit"))
    parser.add_argument("csv", type=Path)
    parser.add_argument("profile", type=Path)
    parser.add_argument("experiment", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--algorithm", choices=ALGORITHMS)
    args = parser.parse_args()
    if args.stage != "validation" and args.algorithm is None:
        parser.error("test and demo-refit require an explicitly selected --algorithm")
    if args.stage == "validation" and args.algorithm is not None:
        parser.error("validation compares both baseline algorithms")
    experiment = json.loads(args.experiment.read_text(encoding="utf-8-sig"))
    snapshot = load_snapshot(args.csv, args.profile)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.stage == "demo-refit":
        fit = experiment["demo_fit"]
        series = covered_series(
            snapshot.series["company"]["company"], snapshot.complete, fit["start"], fit["end"]
        )
        if not series or max(series) != fit["end"]:
            raise ValueError("Complete-month training series does not reach the demo fit boundary")
        Baseline.fit(args.algorithm, series).save(args.output)
    else:
        algorithms = ALGORITHMS if args.stage == "validation" else (args.algorithm,)
        report = evaluate(snapshot, experiment, args.stage, algorithms)
        if args.stage == "validation":
            report["selected_baseline"] = choose_baseline(report)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
