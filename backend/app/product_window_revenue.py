"""Compare pooled rolling-window models on the one-month product revenue experiment."""

import argparse
import csv
import json
from datetime import date
from itertools import pairwise
from pathlib import Path

import numpy as np
import xgboost as xgb

from app.canonical_csv import money_units
from app.forecast_metrics import percentage_errors

WINDOW_DAYS = 28
MIN_HISTORY_DAYS = 84
TARGET_WAPE = 25.0
MAX_ABSOLUTE_BIAS = 5.0
MIN_IMPROVEMENT_POINTS = 5.0


def month_start(month):
    return date.fromisoformat(month + "-01")


def next_month(month):
    current = month_start(month)
    return date(current.year + (current.month == 12), current.month % 12 + 1, 1)


class ProductWindows:
    def __init__(self, start, revenue, quantity, invoice_count):
        self.start = start
        self.revenue = revenue
        self.totals = [
            self.prefix(values) for values in (revenue, quantity, invoice_count, revenue > 0)
        ]

    @staticmethod
    def prefix(values):
        return np.pad(values.cumsum(axis=1), ((0, 0), (1, 0)))

    def features(self, start, end):
        if not MIN_HISTORY_DAYS <= start < end:
            raise ValueError("Expected at least 84 historical days and a positive forecast window")
        duration = end - start
        widths = np.array([7, 14, 28, 56, 84, 112, 168])
        left = np.maximum(0, start - widths)
        revenue, quantity, invoices, activity = [
            values[:, start, None] - values[:, left] for values in self.totals
        ]
        scale = np.maximum(10000, revenue[:, 4] / 3)
        week_edges = start - 7 * np.arange(12, -1, -1)
        weeks = np.diff(self.totals[0][:, week_edges], axis=1)
        open_days = self.revenue[:, start - 84 : start].any(axis=0)
        active_days = self.revenue[:, start - 84 : start][:, open_days] > 0
        gap = active_days.shape[1] - np.max(
            np.where(active_days, np.arange(active_days.shape[1]) + 1, 0), axis=1, initial=0
        )
        typical = np.median(weeks, axis=1) * duration / 7
        annual_left = start - 364
        annual = np.full(len(scale), np.nan)
        seasonal_ratio = np.full(len(scale), np.nan)
        if annual_left >= 56:
            past = self.totals[0]
            annual = past[:, annual_left + duration] - past[:, annual_left]
            annual_level = (past[:, annual_left] - past[:, annual_left - 56]) * duration / 56
            # Shrink the seasonal ratio to the portfolio ratio for products with thin history.
            portfolio = annual.sum() / max(1, annual_level.sum())
            prior = 0.75 * scale
            seasonal_ratio = (annual + prior * portfolio) / (annual_level + prior)
        weekdays = np.bincount((self.start.weekday() + np.arange(start, end)) % 7, minlength=7)
        columns = [
            np.log1p(scale / 10000),
            revenue / scale[:, None],
            quantity / np.maximum(1, quantity[:, 4, None] / 3),
            invoices / np.maximum(1, invoices[:, 4, None] / 3),
            activity / np.minimum(widths, start),
            np.log1p(invoices[:, 4]),
            np.log1p(quantity[:, 4]),
            np.log1p(revenue / np.maximum(quantity, 1) / 10000),
            gap,
            np.max(weeks, axis=1) / scale,
            typical / scale,
            np.median(weeks[:, -4:], axis=1) / scale,
            np.log1p(revenue[:, 4].sum() / max(1, revenue[:, 6].sum())) * np.ones(len(scale)),
            np.broadcast_to(weekdays / duration, (len(scale), 7)),
        ]
        columns_seasonal = [annual / scale, seasonal_ratio]
        return np.column_stack(columns), np.column_stack(columns_seasonal), scale, seasonal_ratio

    def actual(self, start, end):
        return self.totals[0][:, end] - self.totals[0][:, start]


def load_windows(path, products, first, last):
    positions = {product: index for index, product in enumerate(products)}
    shape = (len(products), (last - first).days)
    revenue = np.zeros(shape, dtype=np.int64)
    quantity = np.zeros(shape, dtype=np.int64)
    invoice_count = np.zeros(shape, dtype=np.int64)
    invoices = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            product = positions.get(row["product_id"])
            day = date.fromisoformat(row["sale_date"])
            if product is None or not first <= day < last:
                continue
            index = (product, (day - first).days)
            revenue[index] += money_units(row["revenue"])
            quantity[index] += int(row["quantity"])
            invoice = (*index, row["invoice_no"])
            if invoice not in invoices:
                invoice_count[index] += 1
                invoices.add(invoice)
    return ProductWindows(first, revenue, quantity, invoice_count)


def forecasts(windows, months):
    training = []
    last_origin = (month_start(months[-1]) - windows.start).days
    for boundary in range(MIN_HISTORY_DAYS, last_origin - WINDOW_DAYS + 1, 7):
        end = boundary + WINDOW_DAYS
        features, seasonal, scale, _ = windows.features(boundary, end)
        training.append((end, features, seasonal, windows.actual(boundary, end) / scale, scale))
    predictions = {}
    for month in months:
        start = (month_start(month) - windows.start).days
        end = (next_month(month) - windows.start).days
        features, seasonal, scale, ratio = windows.features(start, end)
        history = [row for row in training if row[0] <= start]
        if not history:
            raise ValueError(f"No closed training windows at the start of {month}")
        targets = np.concatenate([row[3] for row in history])
        weights = np.concatenate([row[4] for row in history]) / 10000
        fit = np.concatenate([row[1] for row in history])
        fit_seasonal = np.column_stack((fit, np.concatenate([row[2] for row in history])))
        candidates = {}
        for use_seasonal in (False, True):
            matrix = fit_seasonal if use_seasonal else fit
            inputs = np.column_stack((features, seasonal)) if use_seasonal else features
            for name, objective, alpha, depth, log_target in (
                ("log", "reg:squarederror", None, 4, True),
                ("median", "reg:quantileerror", 0.5, 4, False),
                ("q60", "reg:quantileerror", 0.6, 4, False),
                ("huber", "reg:pseudohubererror", None, 4, False),
                ("tweedie", "reg:tweedie", None, 3, False),
            ):
                params = dict(
                    objective=objective,
                    tree_method="hist",
                    eta=0.05,
                    max_depth=depth,
                    nthread=3,
                    seed=42,
                )
                if alpha is not None:
                    params["quantile_alpha"] = alpha
                train = xgb.QuantileDMatrix(
                    matrix,
                    label=np.log1p(targets) if log_target else targets,
                    weight=weights,
                    nthread=3,
                )
                model = xgb.train(params, train, num_boost_round=130)
                pred = model.inplace_predict(inputs)
                if log_target:
                    pred = np.expm1(pred)
                pred = np.maximum(0, pred) * scale * (end - start) / WINDOW_DAYS
                name += "_seasonal_features" if use_seasonal else ""
                candidates[name] = pred
                candidates[name + "_prior_calendar"] = (
                    pred * np.clip(np.nan_to_num(ratio, nan=1), 0.2, 4) ** 0.5
                )
        predictions[month] = candidates
        print(month, "complete origins", len(history), flush=True)
    return predictions


def load_reference(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    index = {(row["month"], row["product"]): row for row in rows}
    months = sorted({month for month, _ in index})
    products = sorted({product for _, product in index})
    if not index or len(rows) != len(index) or len(index) != len(months) * len(products):
        raise ValueError("Expected a full product-month panel with unique rows")
    values = np.array(
        [
            [[int(index[month, product][col]) for product in products] for month in months]
            for col in ("actual_units", "forecast_units")
        ]
    )
    if np.any(values < 0):
        raise ValueError("Expected nonnegative reference forecasts and actuals")
    return months, products, *values


def score(actual, forecast):
    if np.any(~np.isfinite(forecast)) or np.any(forecast < 0):
        raise ValueError("Expected finite nonnegative forecasts")
    error = forecast - actual
    return percentage_errors(actual.sum().item(), np.abs(error).sum().item(), error.sum().item())


def reconcile_monthly_totals(predictions, reference):
    totals = predictions.sum(axis=1, keepdims=True)
    return np.where(
        totals > 0,
        predictions * reference.sum(axis=1, keepdims=True) / np.where(totals > 0, totals, 1),
        reference,
    )


def calibrate(predictions, reference, preserve_totals, scale):
    if preserve_totals:
        return reconcile_monthly_totals(predictions, reference)
    return predictions * scale


def choose_candidate(predictions, months, actual, reference):
    """Fit calibration and blend weights using the selection months only."""
    if actual.sum() <= 0:
        raise ValueError("Selection period requires positive total revenue")
    best = (score(actual, reference)["wape_percent"], "reference", 0, False, 1)
    for name in predictions[months[0]]:
        prediction = np.stack([predictions[month][name] for month in months])
        scale = actual.sum() / max(1, prediction.sum())
        for preserve_totals in (False, True):
            adjusted = calibrate(prediction, reference, preserve_totals, scale)
            for gain in (0.25, 0.5, 0.75, 1):
                blended = np.rint((1 - gain) * reference + gain * adjusted)
                metrics = score(actual, blended)
                choice = (metrics["wape_percent"], name, gain, preserve_totals, scale)
                if abs(metrics["bias_percent"]) <= MAX_ABSOLUTE_BIAS and choice < best:
                    best = choice
    return best[1:]


def apply_candidate(predictions, months, reference, choice):
    name, gain, preserve_totals, scale = choice
    if gain == 0:
        return reference
    prediction = np.stack([predictions[month][name] for month in months])
    adjusted = calibrate(prediction, reference, preserve_totals, scale)
    return np.rint((1 - gain) * reference + gain * adjusted)


def run(args, generate=None):
    selection_months, products, selection_actual, selection_reference = load_reference(
        args.selection
    )
    control_months, control_products, control_actual, control_reference = load_reference(
        args.control
    )
    if products != control_products or selection_months[-1] >= control_months[0]:
        raise ValueError("Expected one fixed cohort and selection months strictly before control")
    months = selection_months + control_months
    if any(next_month(previous) != month_start(current) for previous, current in pairwise(months)):
        raise ValueError("Expected consecutive selection and control months")
    windows = load_windows(
        args.csv, products, month_start(args.history_start), next_month(months[-1])
    )
    for month, actual in zip(months, np.vstack((selection_actual, control_actual)), strict=True):
        start = (month_start(month) - windows.start).days
        end = (next_month(month) - windows.start).days
        if not np.array_equal(windows.actual(start, end), actual):
            raise ValueError(f"Canonical data does not match reference actuals in {month}")
    predictions = (
        forecasts(windows, months) if generate is None else generate(windows, months, products)
    )
    choice = choose_candidate(predictions, selection_months, selection_actual, selection_reference)
    name, gain, same_month_total, scale = choice
    selection = apply_candidate(predictions, selection_months, selection_reference, choice)
    control = apply_candidate(predictions, control_months, control_reference, choice)
    control_before = score(control_actual, control_reference)
    control_after = score(control_actual, control)
    if control_actual.sum() <= 0:
        raise ValueError("Control period requires positive total revenue")
    improvement = control_before["wape_percent"] - control_after["wape_percent"]
    report = {
        "classification": "seen_historical_exploration",
        "method": name,
        "blend_weight": gain,
        "preserve_reference_month_totals": same_month_total,
        "selection_scale": None if same_month_total or gain == 0 else scale,
        "products": len(products),
        "selection_rows": selection_actual.size,
        "control_rows": control_actual.size,
        "selection_reference": score(selection_actual, selection_reference),
        "selection_candidate": score(selection_actual, selection),
        "historical_control_reference": control_before,
        "historical_control_candidate": control_after,
        "improvement_points": improvement,
        "meets_historical_target_wape": control_after["wape_percent"] <= TARGET_WAPE,
        "meets_historical_improvement": improvement >= MIN_IMPROVEMENT_POINTS,
        "meets_historical_bias": abs(control_after["bias_percent"]) <= MAX_ABSOLUTE_BIAS,
        "by_control_month": {
            month: {"reference": score(actual, base), "candidate": score(actual, candidate)}
            for month, actual, base, candidate in zip(
                control_months, control_actual, control_reference, control, strict=True
            )
        },
    }
    print(json.dumps(report, indent=2), flush=True)
    if args.output:
        with args.output.open("x", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(
                (
                    "partition",
                    "month",
                    "product",
                    "actual_units",
                    "reference_units",
                    "forecast_units",
                )
            )
            for partition, parts in (
                ("selection", (selection_months, selection_actual, selection_reference, selection)),
                (
                    "historical_control",
                    (control_months, control_actual, control_reference, control),
                ),
            ):
                for month, actual, base, candidate in zip(*parts, strict=True):
                    writer.writerows(
                        (partition, month, product, int(y), int(r), int(p))
                        for product, y, r, p in zip(products, actual, base, candidate, strict=True)
                    )


def experiment_parser(description):
    parser = argparse.ArgumentParser(description=description)
    for field in ("csv", "selection", "control"):
        parser.add_argument(field, type=Path)
    parser.add_argument("--history-start", default="2009-12")
    parser.add_argument("--output", type=Path)
    return parser


if __name__ == "__main__":
    run(experiment_parser(__doc__).parse_args())
