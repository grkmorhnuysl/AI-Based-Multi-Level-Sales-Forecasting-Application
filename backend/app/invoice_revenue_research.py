"""Measure invoice-level features and GBP-aligned median loss at fixed origins."""

import argparse
import csv
import json
from collections import defaultdict
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import xgboost as xgb

from app.backtest import fixed_origin_rows
from app.baselines import future_months
from app.canonical_csv import money_units
from app.fixed_horizon_revenue import ACTIVITY_SEASONAL, HORIZONS, activity_predictions
from app.forecast_metrics import summarize
from app.model_series import load_snapshot, month_index
from app.pooled_absolute_revenue import (
    MINIMUM_PREFIX,
    SCOPES,
    direct_training_rows,
    history_features,
    monthly_matrix,
    with_lead,
)
from app.pooled_features import prepare_pooled_features


@dataclass(frozen=True)
class InvoicePanel:
    count: np.ndarray
    revenue: np.ndarray
    largest: np.ndarray

    def select(self, positions):
        return InvoicePanel(self.count[positions], self.revenue[positions], self.largest[positions])


def invoice_panels(path, entities, months):
    positions = {
        scope: {entity: i for i, entity in enumerate(ids)} for scope, ids in entities.items()
    }
    calendar = {month: i for i, month in enumerate(months)}
    totals = {scope: defaultdict(int) for scope in SCOPES}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            month = calendar.get(row["sale_date"][:7])
            if month is None:
                continue
            amount = money_units(row["revenue"])
            for scope in SCOPES:
                entity = positions[scope].get(row[f"{scope}_id"].strip())
                if entity is not None:
                    totals[scope][entity, month, row["invoice_no"]] += amount

    panels = {}
    for scope, invoices in totals.items():
        shape = len(positions[scope]), len(months)
        count = np.zeros(shape, dtype=np.int64)
        revenue = np.zeros_like(count)
        largest = np.zeros_like(count)
        for (entity, month, _invoice), amount in invoices.items():
            count[entity, month] += 1
            revenue[entity, month] += amount
            largest[entity, month] = max(largest[entity, month], amount)
        panels[scope] = InvoicePanel(count, revenue, largest)
    return panels


def invoice_features(panel, positions, cutoff):
    count = panel.count[positions, :cutoff]
    revenue = panel.revenue[positions, :cutoff]
    largest = panel.largest[positions, :cutoff]
    typical_count = count.sum(axis=1) / np.maximum(1, (count > 0).sum(axis=1))
    ticket = revenue.sum(axis=1) / np.maximum(1, count.sum(axis=1))
    recent_count = count[:, -3:].sum(axis=1)
    recent_ticket = revenue[:, -3:].sum(axis=1) / np.maximum(1, recent_count)
    concentration = largest / np.maximum(1, revenue)
    return np.column_stack(
        (
            np.log1p(typical_count),
            np.log1p(ticket / 10000),
            count[:, -1] / np.maximum(1, typical_count),
            recent_count / (3 * np.maximum(1, typical_count)),
            recent_ticket / np.maximum(1, ticket),
            concentration[:, -1],
            concentration[:, -3:].mean(axis=1),
        )
    )


def compare_medians(training, invoices, eligible_positions, horizon):
    cutoff = training.shape[1]
    base, scale_at_origin = history_features(training[eligible_positions])
    extra = invoice_features(invoices, eligible_positions, cutoff)
    max_lead = cutoff - MINIMUM_PREFIX
    predictions = {}
    for family, feature_builder, history in (
        ("revenue", None, base),
        (
            "invoice",
            lambda positions, end: invoice_features(invoices, positions, end),
            np.column_stack((base, extra)),
        ),
    ):
        inputs, labels, scales = direct_training_rows(training, extra_features=feature_builder)
        future = np.concatenate(
            [with_lead(history, min(lead, max_lead)) for lead in range(1, horizon + 1)]
        )
        for weighting, weights in (("sqrt", np.sqrt(scales)), ("gbp", scales)):
            data = xgb.DMatrix(inputs, label=labels, weight=weights, nthread=2)
            model = xgb.train(
                {
                    "objective": "reg:quantileerror",
                    "quantile_alpha": 0.5,
                    "tree_method": "hist",
                    "max_depth": 3,
                    "eta": 0.05,
                    "nthread": 2,
                    "seed": 42,
                },
                data,
                num_boost_round=120,
            )
            values = model.inplace_predict(future).reshape(horizon, len(history)).T
            predictions[f"{family}_{weighting}"] = np.maximum(0, values) * scale_at_origin[:, None]
    return predictions


def separate_invoice_forecasts(invoices, positions, cutoff, horizon):
    """Forecast order frequency and typical transaction value from closed months."""
    count = invoices.count[positions, :cutoff]
    revenue = invoices.revenue[positions, :cutoff]
    monthly_ticket = revenue / np.maximum(1, count)
    ticket = (
        np.array([np.median(values[values > 0]) for values in monthly_ticket], dtype=float) / 10000
    )
    previous_year = count[:, -12:]
    frequency = 0.5 * np.median(previous_year, axis=1) + 0.5 * np.median(count[:, -6:], axis=1)
    seasonal_count = previous_year[:, np.arange(horizon) % 12]
    settled_frequency = np.repeat(frequency[:, None], horizon, axis=1)
    return {
        "order_frequency_x_ticket": settled_frequency * ticket[:, None],
        "seasonal_order_frequency_x_ticket": (0.75 * settled_frequency + 0.25 * seasonal_count)
        * ticket[:, None],
    }


def describe_spikes(invoices, eligible_positions, cutoff, horizon):
    """Attribute observed revenue changes to order counts and average invoice value."""
    past_count = invoices.count[eligible_positions, :cutoff]
    past_revenue = invoices.revenue[eligible_positions, :cutoff]
    past_ticket = past_revenue.sum(axis=1) / np.maximum(1, past_count.sum(axis=1))
    typical_count = np.median(past_count, axis=1)
    threshold = np.array([2 * np.median(values[values > 0]) for values in past_revenue])
    targets = slice(cutoff, cutoff + horizon)
    actual_count = invoices.count[eligible_positions, targets]
    actual = invoices.revenue[eligible_positions, targets]
    largest = invoices.largest[eligible_positions, targets]
    spike = actual > threshold[:, None]
    ticket = actual / np.maximum(1, actual_count)
    count_effect = (actual_count - typical_count[:, None]) * (ticket + past_ticket[:, None]) / 2
    ticket_effect = (ticket - past_ticket[:, None]) * (actual_count + typical_count[:, None]) / 2
    dominant_invoice = 2 * largest >= actual
    return {
        "spike_months": int(spike.sum()),
        "spike_months_mostly_count_effect": int((spike & (count_effect > ticket_effect)).sum()),
        "spike_months_invoice_at_least_half": int((spike & dominant_invoice).sum()),
        "spike_revenue_share": float(actual[spike].sum() / actual.sum()) if actual.sum() else None,
        "largest_invoice_share_in_spikes": (
            float(largest[spike].sum() / actual[spike].sum()) if spike.any() else None
        ),
    }


def evaluate(path, snapshot, experiment):
    development = experiment["development_fit"]
    origins = ((development, HORIZONS), (experiment["test_fit"], (experiment["test"]["horizon"],)))
    start, end = development["start"], experiment["demo_fit"]["end"]
    calendar = (start, *future_months(start, month_index(end) - month_index(start)))
    training_entities = {
        scope: monthly_matrix(snapshot, scope, origins[-1][0])[0] for scope in SCOPES
    }
    invoices = invoice_panels(path, training_entities, calendar)
    results = {}
    for fit, horizons in origins:
        end = calendar.index(fit["end"]) + 1
        months = future_months(fit["end"], max(horizons))
        scoring = {"start": months[0], "end": months[-1], "horizon": len(months)}
        scope_results = {}
        for scope in SCOPES:
            ids = training_entities[scope]
            all_positions = {entity: i for i, entity in enumerate(ids)}
            entities = prepare_pooled_features(snapshot, experiment, scope).eligible_entities
            expected_ids, expected_values = monthly_matrix(snapshot, scope, fit)
            panel = invoices[scope].select([all_positions[entity] for entity in expected_ids])
            training = panel.revenue[:, :end] / 10000
            if not np.array_equal(training, expected_values):
                raise ValueError(f"Invoice revenue does not match the snapshot for {scope}")
            positions_by_id = {entity: i for i, entity in enumerate(expected_ids)}
            positions = [positions_by_id[entity] for entity in entities]
            predictions = compare_medians(training, panel, positions, len(months))
            predictions.update(separate_invoice_forecasts(panel, positions, end, len(months)))
            reference = fixed_origin_rows(
                snapshot,
                scope,
                entities,
                fit,
                scoring,
                activity_predictions,
                experiment_id="invoice-revenue-research",
            )
            rows = reference[ACTIVITY_SEASONAL]
            actuals = np.array([row.actual for row in rows]).reshape(len(entities), -1)
            if not np.array_equal(
                panel.revenue[positions, end : end + len(months)] / 10000, actuals
            ):
                raise ValueError(f"Invoice revenue does not match the scoring rows for {scope}")
            median_blend = np.array([row.prediction for row in rows]).reshape(len(entities), -1)
            predictions["quarter_revenue_sqrt"] = (
                0.75 * median_blend + 0.25 * predictions["revenue_sqrt"]
            )
            predictions["quarter_invoice_gbp"] = (
                0.75 * median_blend + 0.25 * predictions["invoice_gbp"]
            )
            for method, values in predictions.items():
                reference[method] = [
                    replace(row, prediction=float(value))
                    for row, value in zip(rows, values.ravel(), strict=True)
                ]
            scope_results[scope] = {
                "methods": {
                    method: {
                        h: summarize(row for row in observations if row.horizon <= h)
                        for h in horizons
                    }
                    for method, observations in reference.items()
                },
                "spikes": {h: describe_spikes(panel, positions, end, h) for h in horizons},
            }
        results[fit["end"]] = {"fit": fit, "scoring": scoring, "scopes": scope_results}
    return {
        "classification": "seen_historical_exploration",
        "mode": "fixed_origin",
        "origins": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("csv", "profile", "experiment", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    snapshot = load_snapshot(args.csv, args.profile)
    experiment = json.loads(args.experiment.read_text(encoding="utf-8-sig"))
    report = evaluate(args.csv, snapshot, experiment)
    with args.output.open("x", encoding="utf-8", newline="\n") as output:
        output.write(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
