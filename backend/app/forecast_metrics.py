"""Unit-aware paired forecast metrics for fixed-origin and rolling experiments."""

from collections import defaultdict
from dataclasses import dataclass, replace
from math import fsum, isfinite, sqrt

from app.model_series import month_index


@dataclass(frozen=True)
class ForecastObservation:
    experiment_id: str
    fold: str
    scope: str
    entity: str
    origin: str
    target_month: str
    horizon: int
    actual: float
    prediction: float
    unit: str


def percentage_errors(actual_total, absolute_error, signed_error):
    return {
        "wape_percent": 100 * absolute_error / actual_total if actual_total else None,
        "bias_percent": 100 * signed_error / actual_total if actual_total else None,
        "percentage_reason": "ZeroActualTotal" if not actual_total else None,
    }


def summarize(rows):
    """Score a nonempty, unique cohort of one experiment, fold, scope and unit."""
    rows = tuple(rows)
    if not rows:
        raise ValueError("At least one forecast observation is required")
    identities = {(r.experiment_id, r.fold, r.scope, r.unit) for r in rows}
    if len(identities) != 1:
        raise ValueError("Metrics require one experiment, fold, scope and unit")
    keys = set()
    for row in rows:
        if (
            type(row.horizon) is not int
            or row.horizon < 1
            or month_index(row.target_month) - month_index(row.origin) != row.horizon
        ):
            raise ValueError("Horizon must match origin and target month")
        if any(not isfinite(value) or value < 0 for value in (row.actual, row.prediction)):
            raise ValueError("Expected finite nonnegative actual and prediction")
        key = (row.entity, row.origin, row.target_month)
        if key in keys:
            raise ValueError("Duplicate forecast observation")
        keys.add(key)
    actual = fsum(r.actual for r in rows)
    predicted = fsum(r.prediction for r in rows)
    errors = [r.prediction - r.actual for r in rows]
    absolute = fsum(abs(error) for error in errors)
    zeros = sum(r.actual == 0 for r in rows)
    return {
        "unit": rows[0].unit,
        "observations": len(rows),
        "series": len({r.entity for r in rows}),
        "zero_actuals": zeros,
        "mae": absolute / len(rows),
        "rmse": sqrt(fsum(error * error for error in errors) / len(rows)),
        **percentage_errors(actual, absolute, predicted - actual),
        "mape_percent": (
            None
            if zeros
            else 100 * fsum(abs(r.prediction - r.actual) / r.actual for r in rows) / len(rows)
        ),
        "mape_reason": "ZeroActual" if zeros else None,
    }


def compare(reference, candidate):
    """Compare only identical observations, including their recorded actuals."""
    reference, candidate = tuple(reference), tuple(candidate)
    baseline = summarize(reference)
    proposed = summarize(candidate)

    def indexed(rows):
        return {
            (
                r.experiment_id,
                r.fold,
                r.scope,
                r.entity,
                r.origin,
                r.target_month,
                r.horizon,
                r.unit,
            ): r.actual
            for r in rows
        }

    if indexed(reference) != indexed(candidate):
        raise ValueError("Methods must use identical observations and actuals")
    old = baseline["mae"]
    return {
        "reference": baseline,
        "candidate": proposed,
        "relative_mae_improvement": (old - proposed["mae"]) / old if old else None,
        "relative_mae_reason": "ZeroReferenceMAE" if not old else None,
        "rmse_no_worse": proposed["rmse"] <= baseline["rmse"],
    }


def fixed_horizon_metrics(rows):
    """Score each step and prefix, including errors on cumulative entity totals."""
    steps = defaultdict(list)
    origins = set()
    for row in rows:
        origins.add(row.origin)
        steps[row.horizon].append(row)
    if len(origins) != 1 or sorted(steps) != list(range(1, len(steps) + 1)):
        raise ValueError("Expected all consecutive steps from one fixed origin")
    entities = {row.entity for row in steps[1]}
    if any({row.entity for row in group} != entities for group in steps.values()):
        raise ValueError("The fixed-origin cohort must be identical at each step")
    actual, predicted = defaultdict(list), defaultdict(list)
    result = {"step": {}, "pooled_prefix": {}, "entity_cumulative": {}}
    prefix = []
    for horizon, group in sorted(steps.items()):
        result["step"][horizon] = summarize(group)
        prefix.extend(group)
        result["pooled_prefix"][horizon] = summarize(prefix)
        cumulative = []
        for row in group:
            actual[row.entity].append(row.actual)
            predicted[row.entity].append(row.prediction)
            cumulative.append(
                replace(
                    row, actual=fsum(actual[row.entity]), prediction=fsum(predicted[row.entity])
                )
            )
        result["entity_cumulative"][horizon] = summarize(cumulative)
    return result


def diagnostics(rows):
    """Retain entity and horizon results alongside whole-window totals."""
    rows = tuple(rows)
    overall = summarize(rows)
    by_entity, by_horizon, by_origin = defaultdict(list), defaultdict(list), defaultdict(list)
    for row in rows:
        by_entity[row.entity].append(row)
        by_horizon[row.horizon].append(row)
        by_origin[row.entity, row.origin].append(row)

    totals = []
    for window in by_origin.values():
        horizons = sorted(r.horizon for r in window)
        if horizons != list(range(1, len(window) + 1)):
            raise ValueError("Origin totals require every horizon from one")
        totals.append((fsum(r.actual for r in window), fsum(r.prediction for r in window)))
    volume = fsum(actual for actual, _ in totals)
    return {
        "overall": overall,
        "by_entity": {key: summarize(value) for key, value in sorted(by_entity.items())},
        "by_horizon": {str(key): summarize(value) for key, value in sorted(by_horizon.items())},
        "origin_totals": {
            "windows": len(totals),
            "mae": fsum(abs(predicted - actual) for actual, predicted in totals) / len(totals),
            "wape_percent": (
                100 * fsum(abs(predicted - actual) for actual, predicted in totals) / volume
                if volume
                else None
            ),
            "percentage_reason": "ZeroActualTotal" if not volume else None,
        },
    }
