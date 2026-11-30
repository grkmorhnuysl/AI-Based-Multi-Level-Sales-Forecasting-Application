"""Compare daily purchase-gap forecasts at fixed and monthly-updated origins."""

import argparse
import csv
import json
from datetime import date
from pathlib import Path

import numpy as np

from app.baselines import future_months
from app.canonical_csv import money_units
from app.fixed_horizon_revenue import ACTIVITY_SEASONAL, METHOD, activity_predictions
from app.forecast_metrics import ForecastObservation, fixed_horizon_metrics, summarize
from app.model_series import load_snapshot
from app.pooled_features import prepare_pooled_features
from app.product_window_revenue import load_reference, reconcile_monthly_totals

SCOPES = ("product", "customer")
GAP_EDGES = (1, 2, 3, 4, 5, 6, 7, 8, 11, 15, 22, 29, 43, 57, 85)
PRIOR_DAYS = 28
HISTORY_DAYS = 365


def month_start(month):
    return date.fromisoformat(f"{month}-01")


def load_daily(path, entities, start, end):
    """Index only the frozen entities and complete calendar days."""
    shape = (end - start).days
    indices = {
        scope: {entity: i for i, entity in enumerate(ids)} for scope, ids in entities.items()
    }
    panels = {scope: np.zeros((len(ids), shape), dtype=np.int64) for scope, ids in entities.items()}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            day = (date.fromisoformat(row["sale_date"][:10]) - start).days
            if not 0 <= day < shape:
                continue
            amount = money_units(row["revenue"])
            for scope in SCOPES:
                position = indices[scope].get(row[f"{scope}_id"].strip())
                if position is not None:
                    panels[scope][position, day] += amount
    return panels


def gap_hazard(gaps, elapsed):
    """Estimate discrete hazards from observed risk-days, including the open interval."""
    total_days = gaps.sum() + elapsed
    rate = len(gaps) / total_days if total_days else 0.0
    hazards = np.empty(GAP_EDGES[-1])
    for low, high in zip(GAP_EDGES[:-1], GAP_EDGES[1:], strict=True):
        width = high - low
        exposure = np.clip(gaps - low + 1, 0, width).sum()
        exposure += min(width, max(0, elapsed - low + 1))
        events = ((gaps >= low) & (gaps < high)).sum()
        hazards[low - 1 : high - 1] = (events + PRIOR_DAYS * rate) / (exposure + PRIOR_DAYS)
    low = GAP_EDGES[-1]
    exposure = np.maximum(0, gaps - low + 1).sum() + max(0, elapsed - low + 1)
    hazards[-1] = ((gaps >= low).sum() + PRIOR_DAYS * rate) / (exposure + PRIOR_DAYS)
    return rate, hazards


def project_events(hazards, elapsed, days):
    """Return a daily expectation by propagating probability across gap ages."""
    weights = np.zeros_like(hazards)
    weights[np.arange(len(weights)), np.minimum(elapsed, weights.shape[1] - 1)] = 1.0
    estimates = np.empty((len(weights), days))
    for day in range(days):
        event_mass = weights * hazards
        probability = event_mass.sum(axis=1)
        estimates[:, day] = probability
        remaining = weights - event_mass
        weights[:, 0] = probability
        weights[:, 1:] = remaining[:, :-1]
        weights[:, -1] += remaining[:, -1]
    return estimates


def forecast(panel, data_start, target_start, target_end):
    """Build all inputs before target_start, then propagate without actual-value feedback."""
    cutoff = (target_start - data_start).days
    closed = panel[:, max(0, cutoff - HISTORY_DAYS) : cutoff]
    days = (target_end - target_start).days
    hazards = np.zeros((len(closed), GAP_EDGES[-1]))
    rates, amounts = np.zeros(len(closed)), np.zeros(len(closed))
    elapsed = np.zeros(len(closed), dtype=int)
    for i, history in enumerate(closed):
        events = np.flatnonzero(history)
        if len(events) < 2:
            continue
        elapsed[i] = len(history) - 1 - events[-1]
        gaps = np.diff(events)
        rates[i], hazards[i] = gap_hazard(gaps, elapsed[i])
        positive = history[events] / 10000
        amounts[i] = 0.5 * positive.mean() + 0.5 * np.median(positive)
    daily = project_events(hazards, elapsed, days)
    return daily, rates, amounts


def forecast_candidates(panel, start, months, reference):
    first = month_start(months[0])
    end = month_start(future_months(months[-1], 1)[0])
    daily, rates, amounts = forecast(panel, start, first, end)
    breaks = [(month_start(month) - first).days for month in months] + [(end - first).days]
    counts = np.add.reduceat(daily, breaks[:-1], axis=1).T
    expected = np.diff(breaks)[:, None] * rates
    relative = np.divide(counts, expected, out=np.ones_like(counts), where=expected > 0)
    adjustment = np.clip(relative, 0.4, 1.6)
    level = counts * amounts
    return {
        "renewal_level": level,
        "renewal_reallocation": reconcile_monthly_totals(level, reference),
        "half_renewal_reallocation": 0.5 * reference
        + 0.5 * reconcile_monthly_totals(level, reference),
        "relative_renewal_timing": reconcile_monthly_totals(reference * adjustment, reference),
        "half_relative_renewal_timing": reconcile_monthly_totals(
            reference * (0.5 + 0.5 * adjustment), reference
        ),
    }


def score_period(scope, entities, months, origins, actual, forecasts, fold, *, detailed=False):
    return {
        method: (fixed_horizon_metrics if detailed else summarize)(
            ForecastObservation(
                "daily-renewal-revenue",
                fold,
                scope,
                entity,
                origin,
                month,
                step,
                float(actual[i, j]),
                float(values[i, j]),
                "GBP",
            )
            for i, (month, (origin, step)) in enumerate(zip(months, origins, strict=True))
            for j, entity in enumerate(entities)
        )
        for method, values in forecasts.items()
    }


def historical_scope(
    panel,
    start,
    scope,
    ids,
    monthly_source,
    experiment,
    product_reference,
    *,
    candidate_builder=forecast_candidates,
    detailed=False,
):
    fit = experiment["development_fit"]
    months = future_months(fit["end"], 12)
    history_months = (fit["start"], *future_months(fit["start"], 11), *months)
    end = month_start(future_months(months[-1], 1)[0])
    offsets = [(month_start(month) - start).days for month in history_months]
    offsets.append((end - start).days)
    monthly = np.add.reduceat(panel, offsets[:-1], axis=1).T
    expected = np.array(
        [[monthly_source[entity].get(month, 0) for entity in ids] for month in history_months]
    )
    if not np.array_equal(monthly, expected):
        raise ValueError(f"Daily revenue does not match the canonical monthly series for {scope}")
    actual = monthly[12:] / 10000
    if product_reference is not None and not np.array_equal(monthly[12:], product_reference[0]):
        raise ValueError("Archived product reference has different actuals")

    def base(cutoff, horizon):
        options = [
            activity_predictions(dict(zip(history_months[:cutoff], series, strict=True)), horizon)
            for series in monthly[:cutoff].T
        ]
        return {key: np.array([row[key] for row in options]).T / 10000 for key in options[0]}

    fixed_periods = {}
    for cutoff, horizon in ((12, 12), (18, 6)):
        targets = history_months[cutoff : cutoff + horizon]
        origin = history_months[cutoff - 1]
        reference = base(cutoff, horizon)
        predictions = {
            "reference": reference[ACTIVITY_SEASONAL],
            METHOD: reference[METHOD],
            **candidate_builder(panel, start, targets, reference[ACTIVITY_SEASONAL]),
        }
        steps = [(origin, i + 1) for i in range(horizon)]
        fixed_periods[origin] = {
            size: score_period(
                scope,
                ids,
                targets[:size],
                steps[:size],
                actual[cutoff - 12 : cutoff - 12 + size],
                {name: values[:size] for name, values in predictions.items()},
                f"fixed_{size}",
                detailed=detailed,
            )
            for size in (6, 12)
            if size <= horizon
        }

    rolling = []
    for i, target in enumerate(months):
        reference = base(i + 12, 1)
        active = reference[ACTIVITY_SEASONAL]
        if product_reference is not None:
            active = product_reference[1][i : i + 1] / 10000
        rolling.append(
            {
                "reference": active,
                METHOD: reference[METHOD],
                **candidate_builder(panel, start, (target,), active),
            }
        )
    matrices = {name: np.vstack([row[name] for row in rolling]) for name in rolling[0]}
    steps = [(origin, 1) for origin in history_months[11:-1]]
    rolling_scores = {
        name: score_period(
            scope,
            ids,
            months[span],
            steps[span],
            actual[span],
            {method: data[span] for method, data in matrices.items()},
            name,
        )
        for name, span in (("selection", slice(0, 6)), ("historical_control", slice(6, 12)))
    }
    select = rolling_scores["selection"]
    accepted = [
        name
        for name, metric in select.items()
        if name != METHOD
        and metric["wape_percent"] <= select["reference"]["wape_percent"]
        and metric["rmse"] <= select["reference"]["rmse"]
    ]
    return {
        "fixed": fixed_periods,
        "rolling": rolling_scores,
        "rolling_selection": min(accepted, key=lambda name: select[name]["wape_percent"]),
    }


def main(*, candidate_factory=None, detailed=False):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("csv", "profile", "experiment", "selection", "control", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--all-horizons", action="store_true")
    args = parser.parse_args()
    snapshot = load_snapshot(args.csv, args.profile)
    experiment = json.loads(args.experiment.read_text(encoding="utf-8-sig"))
    fit = experiment["development_fit"]
    entities = {
        scope: prepare_pooled_features(snapshot, experiment, scope).eligible_entities
        for scope in SCOPES
    }
    selected, products, actual_selection, reference_selection = load_reference(args.selection)
    control, control_products, actual_control, reference_control = load_reference(args.control)
    months = future_months(fit["end"], 12)
    coverage = (fit["start"], *future_months(fit["start"], 11), *months)
    if (
        not set(coverage) <= snapshot.complete - snapshot.partial
        or fit["end"] != coverage[11]
        or selected != months[:6]
        or control != months[6:]
        or tuple(products) != entities["product"]
        or products != control_products
    ):
        raise ValueError("Expected the frozen Online Retail II dates and product cohort")
    start = month_start(fit["start"])
    end = month_start(future_months(months[-1], 1)[0])
    panels = load_daily(args.csv, entities, start, end)
    reference = (
        np.vstack((actual_selection, actual_control)),
        np.vstack((reference_selection, reference_control)),
    )
    report = {
        "classification": "seen_historical_exploration",
        "scopes": {
            scope: historical_scope(
                panels[scope],
                start,
                scope,
                ids,
                snapshot.series[scope],
                experiment,
                reference if scope == "product" else None,
                candidate_builder=forecast_candidates
                if candidate_factory is None
                else candidate_factory(),
                detailed=detailed or args.all_horizons,
            )
            for scope, ids in entities.items()
        },
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
