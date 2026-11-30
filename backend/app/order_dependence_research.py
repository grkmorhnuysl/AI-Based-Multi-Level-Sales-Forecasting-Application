"""Measure dependence between quantity, price and invoice frequency on frozen cohorts."""

import argparse
import csv
import json
from collections import Counter
from itertools import combinations
from pathlib import Path

import numpy as np

from app.baselines import future_months
from app.canonical_csv import money_units
from app.fixed_horizon_revenue import ACTIVITY_SEASONAL, activity_predictions
from app.forecast_metrics import ForecastObservation, fixed_horizon_metrics, summarize
from app.model_series import load_snapshot
from app.pooled_features import prepare_pooled_features

SCOPES = ("product", "customer")
COMPONENTS = ("invoice_count", "units_per_invoice", "value_per_unit")


def load_components(path, ids, months):
    """Reconcile invoice counts, quantities and sales without inventing missing buyer IDs."""
    index = {scope: {entity: i for i, entity in enumerate(keys)} for scope, keys in ids.items()}
    calendar = {month: i for i, month in enumerate(months)}
    panels = {
        scope: np.zeros((len(keys), len(months), 3), dtype=np.int64) for scope, keys in ids.items()
    }
    seen = {scope: set() for scope in ids}
    with path.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            month = calendar.get(row["sale_date"][:7])
            if month is None:
                continue
            quantity, units = int(row["quantity"]), money_units(row["revenue"])
            for scope, locations in index.items():
                entity = locations.get(row[f"{scope}_id"])
                if entity is not None:
                    key = (entity, month, row["invoice_no"])
                    cell = panels[scope][entity, month]
                    cell[0] += key not in seen[scope]
                    seen[scope].add(key)
                    cell[1] += quantity
                    cell[2] += units
    return panels


def median_with_weights(values, weights):
    order = np.argsort(values, axis=1, kind="stable")
    sorted_weights = np.take_along_axis(np.broadcast_to(weights, values.shape), order, axis=1)
    cdf = np.cumsum(sorted_weights, axis=1)
    middle = (cdf < cdf[:, -1:] / 2).sum(axis=1)
    return values[np.arange(len(values)), order[np.arange(len(values)), middle]]


def component_values(panel):
    invoices, quantity, units = np.moveaxis(panel, -1, 0)
    return (
        invoices,
        quantity / np.maximum(invoices, 1),
        units / (10000 * np.maximum(quantity, 1)),
    )


def historical_associations(training):
    count, basket, price = component_values(training)
    observed = count > 0
    quantity = training[..., 1]
    pairs = {"quantity_unit_value": (quantity, price), "invoice_count_basket_size": (count, basket)}
    report = {}
    for name, (left, right) in pairs.items():
        correlations = []
        constant = 0
        for x, y, active in zip(left, right, observed, strict=True):
            x, y = np.log(x[active]), np.log(y[active])
            if len(x) < 6 or np.ptp(x) < 1e-12 or np.ptp(y) < 1e-12:
                constant += 1
                continue
            correlations.append(np.corrcoef(x, y)[0, 1])
        report[name] = {
            "series_with_variation": len(correlations),
            "series_with_constant_or_insufficient_history": constant,
            "quartiles": np.quantile(correlations, [0.25, 0.5, 0.75]).tolist()
            if correlations
            else None,
        }
    return report


def forecast(closed, horizon):
    """Use the same month weights with and without historical quantity/price coupling."""
    count, units_per_invoice, price = component_values(closed)
    quantity = closed[..., 1]
    revenues = closed[..., 2] / 10000
    independently_paired = (quantity[:, :, None] * price[:, None, :]).reshape(len(closed), -1)
    cutoff = closed.shape[1]
    ages = np.arange(cutoff - 1, -1, -1)
    weights = 2.0 ** (-ages / 8)
    paired, independent, components = [], [], []
    for target in range(cutoff, cutoff + horizon):
        weighted = weights * (1 + 0.75 * ((target - np.arange(cutoff)) % 12 == 0))
        active = weighted * (quantity > 0)
        joint = (weighted[None, :, None] * active[:, None, :]).reshape(len(closed), -1)
        paired.append(median_with_weights(revenues, weighted))
        independent.append(median_with_weights(independently_paired, joint))
        components.append(
            np.stack(
                (
                    median_with_weights(count, weighted),
                    median_with_weights(units_per_invoice, active),
                    median_with_weights(price, active),
                ),
                axis=-1,
            )
        )
    return np.array(paired), np.array(independent), np.array(components)


def score(scope, entities, origin, targets, actual, candidates, *, detailed=True):
    report = fixed_horizon_metrics if detailed else summarize
    return {
        name: report(
            ForecastObservation(
                "order-dependence",
                targets[0],
                scope,
                entity,
                origin,
                target,
                step,
                float(actual[j, i]),
                float(values[j, i]),
                "GBP",
            )
            for j, target in enumerate(targets)
            for i, entity in enumerate(entities)
            for step in [j + 1]
        )
        for name, values in candidates.items()
    }


def fitted_and_oracle(scope, ids, months, panel, cutoff, horizon):
    origin, targets = months[cutoff - 1], months[cutoff : cutoff + horizon]
    trained = panel[:, :cutoff]
    reference = (
        np.array(
            [
                activity_predictions(dict(zip(months[:cutoff], row, strict=True)), horizon)[
                    ACTIVITY_SEASONAL
                ]
                for row in trained[..., 2]
            ]
        ).T
        / 10000
    )
    paired, independent, fitted = forecast(trained, horizon)
    actual = panel[:, cutoff : cutoff + horizon].transpose(1, 0, 2)
    truth = actual[..., 2] / 10000
    methods = {
        "reference": reference,
        "paired_months": paired,
        "independent_quantity_and_price": independent,
        "paired_blend": 0.5 * (paired + reference),
        "independent_blend": 0.5 * (independent + reference),
        "product_of_component_medians": fitted.prod(axis=-1),
    }
    realized = np.stack(component_values(actual), axis=-1)
    # The marks are undefined in months without orders. Retain fitted marks there.
    realized[..., 1:] = np.where(actual[..., :1] > 0, realized[..., 1:], fitted[..., 1:])
    oracles = {}
    for size in range(1, 4):
        for columns in combinations(range(3), size):
            oracle = fitted.copy()
            oracle[..., columns] = realized[..., columns]
            oracles["actual_" + "_and_".join(COMPONENTS[col] for col in columns)] = oracle.prod(
                axis=-1
            )
    return {
        "forecast": score(scope, ids, origin, targets, truth, methods),
        "future_information_diagnostic": score(
            scope, ids, origin, targets, truth, oracles, detailed=False
        ),
    }


def cold_start(snapshot, ids, scope, cutoff, months):
    totals, counts = Counter(), Counter()
    included = set(ids)
    for entity, series in snapshot.series[scope].items():
        value = sum(series.get(month, 0) for month in months)
        if not value:
            continue
        name = (
            "frozen"
            if entity in included
            else "known_but_ineligible"
            if min(series) <= cutoff
            else "not_yet_seen"
        )
        totals[name] += value
        counts[name] += 1
    return {
        name: {"series_with_sales": counts[name], "share_of_named_revenue": value / totals.total()}
        for name, value in totals.items()
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("csv", "profile", "experiment", "output"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    experiment = json.loads(args.experiment.read_text(encoding="utf-8"))
    snapshot = load_snapshot(args.csv, args.profile)
    first = experiment["development_fit"]["start"]
    months = (first, *future_months(first, 23))
    if not set(months) <= snapshot.complete - snapshot.partial:
        raise ValueError("Expected 24 complete months")
    ids = {
        scope: prepare_pooled_features(snapshot, experiment, scope).eligible_entities
        for scope in SCOPES
    }
    data = load_components(args.csv, ids, months)
    report = {}
    for scope in SCOPES:
        reference = np.array(
            [
                [snapshot.series[scope][entity].get(month, 0) for month in months]
                for entity in ids[scope]
            ]
        )
        if not np.array_equal(reference, data[scope][..., 2]):
            raise ValueError("Transaction aggregation does not match canonical revenue")
        report[scope] = {
            "cold_start": cold_start(snapshot, ids[scope], scope, months[11], months[12:]),
            "development_associations": historical_associations(data[scope][:, :12]),
            "fixed": {
                months[cutoff - 1]: fitted_and_oracle(
                    scope, ids[scope], months, data[scope], cutoff, horizon
                )
                for cutoff, horizon in ((12, 12), (18, 6))
            },
        }
    with args.output.open("x", encoding="utf-8", newline="\n") as output:
        output.write(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
