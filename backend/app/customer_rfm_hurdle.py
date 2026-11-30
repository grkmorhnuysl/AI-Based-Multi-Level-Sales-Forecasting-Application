"""Compare fixed-origin customer revenue forecasts with a pooled RFM hurdle model."""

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
from app.pooled_features import prepare_pooled_features
from app.product_window_revenue import reconcile_monthly_totals

RFM_MEAN = "rfm_hurdle_mean"
RFM_MEDIAN = "rfm_hurdle_median"
RFM_DIRECT_MEAN = "rfm_hurdle_direct_mean"
RFM_DIRECT_MEDIAN = "rfm_hurdle_direct_median"
SCALE_FLOOR = 10000
TRAINING_OPTIONS = {
    "tree_method": "hist",
    "max_depth": 3,
    "eta": 0.065,
    "nthread": 2,
    "seed": 42,
}


@dataclass(frozen=True)
class CustomerHistory:
    customers: tuple[str, ...]
    months: tuple[str, ...]
    invoices: np.ndarray
    revenue: np.ndarray


@dataclass(frozen=True)
class RfmFeatures:
    recency: np.ndarray
    spending: np.ndarray
    frequency_and_value: np.ndarray

    def matrix(self, recency):
        return np.column_stack((np.log1p(recency), self.frequency_and_value))


def load_customer_history(path, months):
    """Aggregate only invoices from the months provided to the training run."""
    calendar = {month: index for index, month in enumerate(months)}
    counts = defaultdict(set)
    revenue = defaultdict(int)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            month = calendar.get(row["sale_date"][:7])
            customer = row["customer_id"].strip()
            if month is None or not customer:
                continue
            key = (customer, month)
            counts[key].add(row["invoice_no"])
            revenue[key] += money_units(row["revenue"])

    customers = tuple(sorted({key[0] for key in counts}))
    customer_index = {customer: index for index, customer in enumerate(customers)}
    invoices = np.zeros((len(customers), len(months)), dtype=np.int64)
    totals = np.zeros_like(invoices)
    for (customer, month), numbers in counts.items():
        index = customer_index[customer]
        invoices[index, month] = len(numbers)
        totals[index, month] = revenue[customer, month]
    return CustomerHistory(customers, months, invoices, totals)


def features(invoices, revenue):
    active = invoices > 0
    months = np.arange(invoices.shape[1])
    latest = np.where(active, months, -1).max(axis=1)
    recency = len(months) - 1 - latest
    tenure = len(months) - np.argmax(active, axis=1)
    active_six = active[:, -6:].sum(axis=1)
    recent_revenue = revenue[:, -6:].sum(axis=1)
    historical_average = revenue.sum(axis=1) / np.maximum(1, active.sum(axis=1))
    # Retain a prior from the customer's older history when recent purchases are sparse.
    spending = np.maximum(SCALE_FLOOR, (recent_revenue + 2 * historical_average) / (active_six + 2))
    frequency_and_value = np.column_stack(
        (
            np.log1p(tenure),
            active.sum(axis=1) / tenure,
            active_six,
            active[:, -3:].sum(axis=1),
            np.log1p(invoices[:, -3:].sum(axis=1)),
            np.log1p(invoices[:, -6:].sum(axis=1)),
            np.log1p(spending / 10000),
            np.log1p(revenue[:, -3:].sum(axis=1) / spending),
            np.log1p(recent_revenue / spending),
            np.log1p(historical_average / 10000),
        )
    )
    return RfmFeatures(recency, spending, frequency_and_value)


def fit_hurdle(history):
    matrices, actions, weights = [], [], []
    for cutoff in range(3, len(history.months)):
        invoices = history.invoices[:, :cutoff]
        known = invoices.any(axis=1)
        if not known.any():
            continue
        rfm = features(invoices[known], history.revenue[known, :cutoff])
        matrices.append(rfm.matrix(rfm.recency))
        actions.append(history.revenue[known, cutoff] / rfm.spending)
        weights.append(np.sqrt(rfm.spending / 10000))

    return fit_estimators(matrices, actions, weights)


def fit_estimators(matrices, actions, weights):
    if not matrices:
        raise ValueError("RFM training requires customers observed before a closed target month")
    matrix = np.concatenate(matrices)
    target = np.concatenate(actions)
    positive = target > 0
    if positive.all() or not positive.any():
        raise ValueError("Hurdle fitting requires both purchase and no-purchase months")
    occurrence = xgb.DMatrix(matrix, label=positive.astype(float), nthread=2)
    probability = xgb.train(
        {**TRAINING_OPTIONS, "objective": "binary:logistic"}, occurrence, num_boost_round=100
    )
    spending = xgb.DMatrix(
        matrix[positive],
        label=target[positive],
        weight=np.concatenate(weights)[positive],
        nthread=2,
    )
    mean = xgb.train({**TRAINING_OPTIONS, "objective": "reg:gamma"}, spending, num_boost_round=100)
    median = xgb.train(
        {**TRAINING_OPTIONS, "objective": "reg:quantileerror", "quantile_alpha": 0.5},
        spending,
        num_boost_round=100,
    )
    return probability, mean, median


def direct_features(rfm, horizon):
    return np.column_stack((rfm.matrix(rfm.recency), np.full(len(rfm.recency), np.log1p(horizon))))


def fit_direct_hurdle(history):
    matrices, actions, weights = [], [], []
    for cutoff in range(3, len(history.months)):
        invoices = history.invoices[:, :cutoff]
        known = invoices.any(axis=1)
        if not known.any():
            continue
        rfm = features(invoices[known], history.revenue[known, :cutoff])
        for target in range(cutoff, len(history.months)):
            matrices.append(direct_features(rfm, target - cutoff + 1))
            actions.append(history.revenue[known, target] / rfm.spending)
            weights.append(np.sqrt(rfm.spending / 10000))
    return fit_estimators(matrices, actions, weights)


def roll_purchase_probabilities(initial_recency, probabilities, amounts, horizon):
    """Advance the distribution of last-purchase ages using predicted purchase probabilities."""
    states = np.zeros_like(probabilities, dtype=float)
    states[np.arange(len(states)), initial_recency] = 1
    purchase_chance = []
    revenue = []
    for _ in range(horizon):
        purchases = states * probabilities
        purchase_probability = purchases.sum(axis=1)
        purchase_chance.append(purchase_probability)
        revenue.append((purchases[:, :, None] * amounts).sum(axis=1))

        unpurchased = states - purchases
        states[:, 0] = purchase_probability
        states[:, 1:] = unpurchased[:, :-1]
        states[:, -1] += unpurchased[:, -1]

    return np.stack(purchase_chance, axis=1), np.stack(revenue, axis=1)


def cohort_features(history, entities):
    index = {customer: i for i, customer in enumerate(history.customers)}
    positions = [index[entity] for entity in entities]
    return features(history.invoices[positions], history.revenue[positions])


def forecast_customers(rfm, modeled_ages, horizon, models):
    # Use the last modeled state for any recency beyond the observable training window.
    ages = np.arange(modeled_ages)
    customers = len(rfm.recency)
    matrix = np.stack([rfm.matrix(np.full(customers, age)) for age in ages], axis=1)
    matrix = matrix.reshape(-1, matrix.shape[2])
    purchase, mean, median = [m.inplace_predict(matrix).reshape(customers, -1) for m in models]
    amounts = np.maximum(0, np.stack((mean, median), axis=2)) * rfm.spending[:, None, None]
    return roll_purchase_probabilities(rfm.recency, purchase, amounts, horizon)


def forecast_direct(rfm, supported_horizon, horizon, models):
    customers = len(rfm.recency)
    inputs = np.vstack(
        [direct_features(rfm, min(lead, supported_horizon)) for lead in range(1, horizon + 1)]
    )
    purchase, mean, median = [
        m.inplace_predict(inputs).reshape(horizon, customers).T for m in models
    ]
    amounts = np.maximum(0, np.stack((mean, median), axis=2)) * rfm.spending[:, None, None]
    return purchase, purchase[:, :, None] * amounts


def evaluate(path, snapshot, experiment):
    fit = experiment["development_fit"]
    months = (
        fit["start"],
        *future_months(fit["start"], month_index(fit["end"]) - month_index(fit["start"])),
    )
    if len(months) < 12:
        raise ValueError("RFM comparison requires twelve or more complete training months")
    horizon = max(HORIZONS)
    targets = future_months(fit["end"], horizon)
    entities = prepare_pooled_features(snapshot, experiment, "customer").eligible_entities
    if not entities:
        raise ValueError("No eligible customers in the frozen cohort")
    rows = fixed_origin_rows(
        snapshot,
        "customer",
        entities,
        fit,
        {"start": targets[0], "end": targets[-1], "horizon": horizon},
        activity_predictions,
        experiment_id="customer-rfm-hurdle-fixed-origin",
    )
    history = load_customer_history(path, months)
    rfm = cohort_features(history, entities)
    probability, forecasts = forecast_customers(rfm, len(months), horizon, fit_hurdle(history))
    supported_horizon = len(months) - 3
    direct_probability, direct_forecasts = forecast_direct(
        rfm, supported_horizon, horizon, fit_direct_hurdle(history)
    )
    index = {entity: i for i, entity in enumerate(entities)}
    reference = rows[ACTIVITY_SEASONAL]
    for method, candidate in (
        (RFM_MEAN, forecasts[:, :, 0]),
        (RFM_MEDIAN, forecasts[:, :, 1]),
        (RFM_DIRECT_MEAN, direct_forecasts[:, :, 0]),
        (RFM_DIRECT_MEDIAN, direct_forecasts[:, :, 1]),
    ):
        rows[method] = [
            replace(row, prediction=candidate[index[row.entity], row.horizon - 1] / 10000)
            for row in reference
        ]
    rows["half_activity_half_hurdle"] = [
        replace(base, prediction=(base.prediction + candidate.prediction) / 2)
        for base, candidate in zip(reference, rows[RFM_DIRECT_MEDIAN], strict=True)
    ]
    baseline = np.array([row.prediction for row in reference]).reshape(len(entities), horizon)
    aligned = reconcile_monthly_totals(direct_forecasts[:, :, 1].T / 10000, baseline.T).T
    combined = 0.75 * baseline + 0.25 * aligned
    rows["quarter_rfm_preserve_customer_total"] = [
        replace(row, prediction=float(prediction))
        for row, prediction in zip(reference, combined.ravel(), strict=True)
    ]
    return {
        "classification": "seen_historical_exploration",
        "mode": "fixed_origin",
        "scope": "customer",
        "fit": fit,
        "customers": len(entities),
        "training_customers": len(history.customers),
        "scoring": {h: {"start": targets[0], "end": targets[h - 1]} for h in HORIZONS},
        "mean_monthly_purchase_probability": {
            i + 1: float(value) for i, value in enumerate(probability.mean(axis=0))
        },
        "mean_direct_purchase_probability": {
            i + 1: float(value) for i, value in enumerate(direct_probability.mean(axis=0))
        },
        "maximum_trained_direct_horizon": supported_horizon,
        "methods": {
            method: {
                h: summarize(row for row in observations if row.horizon <= h) for h in HORIZONS
            }
            for method, observations in rows.items()
        },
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
