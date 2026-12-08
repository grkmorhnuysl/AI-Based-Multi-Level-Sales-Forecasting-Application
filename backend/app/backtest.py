"""Build paired GBP observations for fixed-origin backtests."""

import json
from dataclasses import asdict

from app.baselines import future_months
from app.forecast_metrics import ForecastObservation
from app.model_series import covered_series, month_index


def complete_training_cohort(snapshot, scope, entities, start, end):
    complete = snapshot.complete - snapshot.partial
    expected = month_index(end) - month_index(start) + 1
    source = snapshot.series[scope]
    cohort = {entity: covered_series(source[entity], complete, start, end) for entity in entities}
    if any(not series or len(series) != expected for series in cohort.values()):
        raise ValueError("Incomplete training window for a frozen cohort member")
    return cohort


def fixed_origin_rows(
    snapshot, scope, entities, fit, scoring, predict, *, experiment_id, pooled_predict=None
):
    months = future_months(fit["end"], scoring["horizon"])
    if not months or (months[0], months[-1]) != (scoring["start"], scoring["end"]):
        raise ValueError("Expected a complete scoring window immediately after fit")
    complete = snapshot.complete - snapshot.partial
    if not set(months) <= complete:
        raise ValueError("Expected a complete scoring window immediately after fit")

    rows = {}
    methods = None
    cohort = complete_training_cohort(snapshot, scope, entities, fit["start"], fit["end"])
    pooled = pooled_predict(cohort, months) if pooled_predict is not None else {}
    if any(set(forecasts) != set(cohort) for forecasts in pooled.values()):
        raise ValueError("Pooled methods must forecast every frozen cohort member")
    for entity, training in cohort.items():
        source = snapshot.series[scope][entity]
        forecasts = predict(training, len(months)) | {
            method: predictions[entity] for method, predictions in pooled.items()
        }
        if not forecasts or (methods is not None and forecasts.keys() != methods):
            raise ValueError("Every entity must have the same forecast methods")
        methods = forecasts.keys()
        for method, predictions in forecasts.items():
            observations = rows.setdefault(method, [])
            for step, (month, prediction) in enumerate(
                zip(months, predictions, strict=True), start=1
            ):
                observations.append(
                    ForecastObservation(
                        experiment_id,
                        scoring["start"],
                        scope,
                        entity,
                        fit["end"],
                        month,
                        step,
                        source.get(month, 0) / 10_000,
                        prediction / 10_000,
                        "GBP",
                    )
                )
    return rows


def write_observations(path, rows_by_method):
    """Write a new local JSONL artifact without overwriting a previous run."""
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        for method, rows in sorted(rows_by_method.items()):
            for row in rows:
                stream.write(json.dumps({"method": method, **asdict(row)}, allow_nan=False) + "\n")
