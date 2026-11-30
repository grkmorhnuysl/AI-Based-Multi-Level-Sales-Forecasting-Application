"""Measure the first six and all twelve months of one fixed-origin revenue forecast."""

import argparse
import json
from pathlib import Path

from app.backtest import fixed_origin_rows
from app.baselines import Baseline, future_months
from app.forecast_metrics import summarize
from app.forecast_promotion import predict_candidates
from app.median_model import MEDIAN_12, MEDIAN_SCOPES
from app.model_series import load_snapshot
from app.pooled_features import prepare_pooled_features

METHOD = "seasonal_naive"
HORIZONS = (6, 12)
ACTIVITY_MEDIAN = "activity_median_12"
ACTIVITY_SEASONAL = "activity_seasonal_median"


def seasonal_predictions(training, horizon):
    return {METHOD: Baseline.fit(METHOD, training).forecast(horizon)}


def activity_predictions(training, horizon):
    candidates = predict_candidates(training, horizon)
    values = [training[month] for month in sorted(training)][-12:]
    recent_active = sum(value > 0 for value in values[-3:])
    earlier_active_per_quarter = sum(value > 0 for value in values[:-3]) / 3
    activity = min(1, (recent_active + 1) / (earlier_active_per_quarter + 1))
    return {
        METHOD: candidates[METHOD],
        MEDIAN_12: candidates[MEDIAN_12],
        ACTIVITY_MEDIAN: [round(value * activity) for value in candidates[MEDIAN_12]],
        ACTIVITY_SEASONAL: [
            round(value * activity) for value in candidates["quarter_seasonal_median"]
        ],
    }


def evaluate(snapshot, experiment, *, compare_activity=False):
    fit = experiment["development_fit"]
    annual_months = future_months(fit["end"], max(HORIZONS))
    annual_scoring = {
        "start": annual_months[0],
        "end": annual_months[-1],
        "horizon": len(annual_months),
    }
    spans = {
        horizon: {"start": annual_months[0], "end": annual_months[horizon - 1]}
        for horizon in HORIZONS
    }
    results = {}
    comparisons = {}
    for scope in ("company", "country", "product", "customer"):
        entities = (
            ("company",)
            if scope == "company"
            else prepare_pooled_features(snapshot, experiment, scope).eligible_entities
        )
        if not entities:
            raise ValueError(f"No eligible series for {scope}")
        compare_scope = compare_activity and scope in MEDIAN_SCOPES
        annual = fixed_origin_rows(
            snapshot,
            scope,
            entities,
            fit,
            annual_scoring,
            activity_predictions if compare_scope else seasonal_predictions,
            experiment_id="fixed-origin-6-and-12-revenue",
        )
        scores = {
            method: {
                horizon: summarize(row for row in rows if row.horizon <= horizon)
                for horizon in HORIZONS
            }
            for method, rows in annual.items()
        }
        results[scope] = scores.pop(METHOD)
        if compare_scope:
            comparisons[scope] = scores
    report = {
        "classification": "seen_historical_exploration",
        "mode": "fixed_origin",
        "method": METHOD,
        "fit": fit,
        "scoring": spans,
        "scopes": results,
    }
    if compare_activity:
        report["comparisons"] = comparisons
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("csv", "profile", "experiment", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument(
        "--compare-activity",
        action="store_true",
        help="Compare activity-adjusted product and customer forecasts",
    )
    args = parser.parse_args()
    snapshot = load_snapshot(args.csv, args.profile)
    experiment = json.loads(args.experiment.read_text(encoding="utf-8-sig"))
    report = evaluate(snapshot, experiment, compare_activity=args.compare_activity)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
