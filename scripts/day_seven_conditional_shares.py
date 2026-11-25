"""Forecast demand shares from relationships across closed month starts."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from invoice_frequency_value_revenue import invoice_counts
from product_month_start_revenue import load_sales


def month_shapes(cash, begin, end):
    cut = begin + 7
    trailing = cash[:, max(0, begin - 84) : begin]
    level = trailing.sum(axis=1) / trailing.shape[1]
    early = cash[:, begin:cut].sum(axis=1)
    normalizer = np.maximum(10, level * 28)
    earlier = cash[:, max(0, begin - 28) : begin].sum(axis=1)
    features = np.column_stack(
        (
            np.log1p(early / normalizer),
            np.log1p(earlier / normalizer),
            np.log1p(cash[:, max(0, begin - 7) : begin].sum(axis=1) / normalizer),
        )
    )
    actual = cash[:, cut:end].sum(axis=1)
    response = np.log1p(actual / normalizer)
    weights = np.sqrt(normalizer / normalizer.sum())[:, None]
    return features, response, weights, early, actual


def conditional_shape(history, features, weights, ridge, month_weights=None):
    past, remaining = [np.stack(values) for values in zip(*history, strict=True)]
    center = np.average(past, axis=0, weights=month_weights)
    level = np.average(remaining, axis=0, weights=month_weights)
    x = ((past - center) * weights).reshape(len(past), -1)
    upcoming = ((features - center) * weights).ravel()
    response = remaining - level
    if month_weights is not None:
        multiplier = np.sqrt(month_weights / month_weights.mean())[:, None]
        x *= multiplier
        response *= multiplier
    kernel = (x @ x.T) + ridge * np.eye(len(x))
    coefficient = np.linalg.solve(kernel, x @ upcoming)
    return coefficient @ response


def analog_month_weights(history, features, products):
    past = np.stack([previous for previous, _ in history])
    differences = ((past - features) * products) ** 2
    distances = differences.sum(axis=(1, 2))
    bandwidth = max(1e-9, np.median(distances))
    return 0.2 + np.exp(-distances / bandwidth)


def evaluate(
    sales_path,
    source,
    output,
    segmented=False,
    seasonal=False,
    recent=False,
    activity=False,
    analogs=False,
):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    daily = sales["revenue"]
    activity_series = ()
    if activity:
        activity_series = (
            sales["quantity"],
            invoice_counts(sales_path, products, dates),
        )
    history = []
    predictions = {}
    for period in pd.period_range("2010-02", rows.month.max(), freq="M"):
        begin = dates.get_loc(period.start_time)
        features, target, weight, seen, observed = month_shapes(
            daily, begin, begin + period.days_in_month
        )
        for measure in activity_series:
            before = measure[:, max(0, begin - 84) : begin]
            rate = np.maximum(1, before.mean(axis=1) * 7)
            early = measure[:, begin : begin + 7].sum(axis=1)
            trailing = measure[:, begin - 7 : begin].sum(axis=1)
            features = np.column_stack(
                [features, np.log1p(early / rate), np.log1p(trailing / rate)]
            )
        current = rows.month.eq(str(period))
        if current.any():
            group = rows.loc[current]
            np.testing.assert_allclose(seen, group.observed, atol=1e-4)
            np.testing.assert_allclose(observed + seen, group.actual, atol=1e-4)
            shape = group.d4_q0_alloc.to_numpy() - seen
            reference = group.forecast.to_numpy() - seen
            groups = [np.ones(len(products), dtype=bool)]
            if segmented:
                high = weight[:, 0] >= np.quantile(weight[:, 0], 0.8)
                groups = [seen == 0, (seen > 0) & ~high, (seen > 0) & high]
            month_weights = None
            if seasonal or recent:
                age = np.arange(len(history), 0, -1)
                month_weights = np.ones(len(history))
            if seasonal:
                phase = age % 12
                distance = np.minimum(phase, 12 - phase)
                month_weights *= 0.2 + np.exp(-0.5 * (distance / 2.5) ** 2)
            if recent:
                month_weights *= 0.5 ** ((age - 1) / 4)
            for ridge in (0.03, 0.15, 0.75):
                movement = np.zeros(len(products))
                for mask in groups:
                    if not mask.any():
                        continue
                    relative = weight[mask]
                    relative /= np.linalg.norm(relative)
                    subset = [(past[mask], target[mask]) for past, target in history]
                    fitted_weights = month_weights
                    if analogs:
                        fitted_weights = analog_month_weights(
                            subset, features[mask], relative
                        )
                        if month_weights is not None:
                            fitted_weights *= month_weights
                    movement[mask] = conditional_shape(
                        subset, features[mask], relative, ridge, fitted_weights
                    )
                for gain in (0.3, 0.7, 1.3):
                    revised = shape * np.exp(np.clip(gain * movement, -0.55, 0.55))
                    revised *= reference.sum() / revised.sum()
                    tag = f"ridge{ridge}_gain{gain}"
                    predictions.setdefault(tag, np.empty(len(rows)))[current] = (
                        seen + revised
                    )
        history.append((features, target))
    selection = rows.month.le("2011-05")
    for name, forecast in predictions.items():
        rows[name] = forecast
        error = forecast - rows.actual
        print(
            name,
            *[
                (
                    100 * error[mask].abs().sum() / rows.actual[mask].sum(),
                    100 * error[mask].sum() / rows.actual[mask].sum(),
                )
                for mask in (selection, ~selection)
            ],
        )
    rows.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "source", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--segmented", action="store_true")
    parser.add_argument("--seasonal", action="store_true")
    parser.add_argument("--recent", action="store_true")
    parser.add_argument("--activity", action="store_true")
    parser.add_argument("--analogs", action="store_true")
    evaluate(**vars(parser.parse_args()))
