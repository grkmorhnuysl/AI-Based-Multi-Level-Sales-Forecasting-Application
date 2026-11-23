"""Compare a fixed set of simple revenue candidates without changing v1 selection."""

import argparse
import json
from pathlib import Path

from app.backtest import fixed_origin_rows, write_observations
from app.backtest_diagnostics import error_concentration, segment_metrics, training_segments
from app.backtest_policies import validation_policies
from app.baselines import Baseline
from app.forecast_metrics import compare, diagnostics
from app.forecast_promotion import CANDIDATES, REFERENCE, predict_candidates
from app.model_series import load_snapshot
from app.revenue_exploration import METHODS, predict

EXTRA_METHODS = tuple(method for method in METHODS if method != REFERENCE)
SIMPLE_METHODS = (*CANDIDATES, "naive", *EXTRA_METHODS)


def simple_predictions(training, horizon):
    return {
        **predict_candidates(training, horizon),
        "naive": Baseline.fit("naive", training).forecast(horizon),
        **{method: predict(method, training, horizon) for method in EXTRA_METHODS},
    }


def evaluate_simple_fold(
    snapshot, scope, entities, fit, scoring, *, experiment_id, observations_path=None
):
    entities = tuple(sorted(entities))
    if not entities:
        raise ValueError("Expected a nonempty frozen cohort")
    rows = fixed_origin_rows(
        snapshot, scope, entities, fit, scoring, simple_predictions, experiment_id=experiment_id
    )
    reference = rows[REFERENCE]
    thresholds, segments = training_segments(snapshot, scope, entities, fit)
    report = {
        method: {
            "comparison": compare(reference, rows[method]),
            "diagnostics": diagnostics(rows[method]),
            "segment_thresholds": thresholds,
            "segments": segment_metrics(rows[method], segments),
            "largest_errors": error_concentration(rows[method]),
        }
        for method in SIMPLE_METHODS
    }

    if observations_path is not None:
        write_observations(observations_path, rows)
    return report


def select_validation_method(report, *, incumbent, min_mae_gain, max_wape, max_absolute_bias):
    """Return the lowest-MAE eligible candidate, or retain the incumbent."""
    baseline = report[incumbent]["comparison"]["candidate"]
    decisions = {}
    selected = incumbent
    for method, result in report.items():
        if method == incumbent:
            continue
        score = result["comparison"]["candidate"]
        gain = (baseline["mae"] - score["mae"]) / baseline["mae"] if baseline["mae"] else None
        wape, bias = score["wape_percent"], score["bias_percent"]
        checks = {
            "mae": gain is not None and gain >= min_mae_gain,
            "rmse": score["rmse"] <= baseline["rmse"],
            "wape": max_wape is not None and wape is not None and wape <= max_wape,
            "bias": max_absolute_bias is not None
            and bias is not None
            and abs(bias) <= max_absolute_bias,
        }
        decisions[method] = checks
        if (
            all(checks.values())
            and score["mae"] < report[selected]["comparison"]["candidate"]["mae"]
        ):
            selected = method
    return {"selected": selected, "checks": decisions}


def compare_later_fold(snapshot, scope, entities, fit, scoring, later, *, experiment_id):
    """Run candidate policy research with groups fixed before validation."""
    entities = tuple(sorted(entities))
    validation = fixed_origin_rows(
        snapshot, scope, entities, fit, scoring, simple_predictions, experiment_id=experiment_id
    )
    _, bands = training_segments(snapshot, scope, entities, fit)
    segments = {
        entity: f"{profile['volume']}/{profile['zero_share']}" for entity, profile in bands.items()
    }
    scored = fixed_origin_rows(
        snapshot,
        scope,
        entities,
        later["fit"],
        later["scoring"],
        simple_predictions,
        experiment_id=experiment_id,
    )
    return validation_policies(
        validation,
        scored,
        REFERENCE,
        segments,
        minimum_entities=later.get("minimum_entities", 5),
        calibration_method=later.get("calibration_method"),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("profile", type=Path)
    parser.add_argument("fold", type=Path, help="JSON with scope, entities, fit and scoring")
    parser.add_argument("experiment_id")
    parser.add_argument("run_id", help="Unique local output directory within the experiment")
    args = parser.parse_args()
    for value in (args.experiment_id, args.run_id):
        if not value or not value.isascii() or not all(c.isalnum() or c in "-_" for c in value):
            parser.error("Experiment and run IDs must contain only ASCII letters, digits, - or _")
    fold = json.loads(args.fold.read_text(encoding="utf-8-sig"))
    directory = Path("artifacts/evaluations/v2") / args.experiment_id / args.run_id
    directory.mkdir(parents=True)
    snapshot = load_snapshot(args.csv, args.profile)
    report = evaluate_simple_fold(
        snapshot,
        fold["scope"],
        fold["entities"],
        fold["fit"],
        fold["scoring"],
        experiment_id=args.experiment_id,
        observations_path=directory / "observations.jsonl",
    )
    policy = fold.get("validation_policy")
    output = {"experiment_id": args.experiment_id, "methods": report}
    if policy is not None:
        output["validation_selection"] = select_validation_method(report, **policy)
    if later := fold.get("later_comparison"):
        output["later_comparison"] = compare_later_fold(
            snapshot,
            fold["scope"],
            fold["entities"],
            fold["fit"],
            fold["scoring"],
            later,
            experiment_id=args.experiment_id,
        )
    (directory / "report.json").write_text(
        json.dumps(output, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
