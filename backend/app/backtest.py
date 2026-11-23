"""Build paired GBP observations for fixed-origin backtests."""

import json
from dataclasses import asdict

from app.baselines import future_months
from app.forecast_metrics import ForecastObservation
from app.model_series import covered_series, month_index


def fixed_origin_rows(snapshot, scope, entities, fit, scoring, predict, *, experiment_id):
    months = future_months(fit["end"], scoring["horizon"])
    if not months or (months[0], months[-1]) != (scoring["start"], scoring["end"]):
        raise ValueError("Expected a complete scoring window immediately after fit")
    complete = snapshot.complete - snapshot.partial
    if not set(months) <= complete:
        raise ValueError("Expected a complete scoring window immediately after fit")

    expected = month_index(fit["end"]) - month_index(fit["start"]) + 1
    rows = {}
    methods = None
    for entity in entities:
        source = snapshot.series[scope][entity]
        training = covered_series(source, complete, fit["start"], fit["end"])
        if not training or len(training) != expected:
            raise ValueError("Incomplete training window for a frozen cohort member")
        forecasts = predict(training, len(months))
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
