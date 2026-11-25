"""Recalculate product shares from similar historical product-month forecast errors."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from invoice_frequency_value_revenue import invoice_counts
from product_month_start_revenue import load_sales
from scipy.spatial import cKDTree


def predictors(cash, count, dates, month, anchor):
    start = dates.get_loc(pd.Timestamp(month + "-01"))
    cut = start + 7
    recent = cash[:, cut - 28 : cut].sum(axis=1)
    earlier = cash[:, cut - 56 : cut - 28].sum(axis=1)
    long = cash[:, cut - 84 : cut].sum(axis=1) / 3
    week = cash[:, start:cut].sum(axis=1)
    relative = np.maximum(20, (long + anchor) / 2)
    amount = count[:, cut - 28 : cut].sum(axis=1)
    early_count = count[:, start:cut].sum(axis=1)
    new = cash[:, cut - 14 : cut].sum(axis=1)
    old = recent - new
    return (
        np.column_stack(
            [
                np.log1p(relative),
                np.log1p(anchor / relative),
                np.log((week + 15) / (recent / 4 + 15)),
                np.log((recent + 20) / (earlier + 20)),
                np.log((new + 20) / (old + 20)),
                np.log1p(amount),
                np.log1p(early_count),
                np.log1p(recent / np.maximum(1, amount)),
            ]
        ),
        relative,
        week,
    )


def weighted_median(values, weights):
    order = np.argsort(values, axis=1)
    ordered_values = np.take_along_axis(values, order, axis=1)
    ordered_weights = np.take_along_axis(weights, order, axis=1)
    position = np.argmax(
        ordered_weights.cumsum(axis=1)
        >= ordered_weights.sum(axis=1, keepdims=True) / 2,
        axis=1,
    )
    return ordered_values[np.arange(len(position)), position]


def evaluate(sales_path, source, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    cash = load_sales(sales_path, products, dates)["revenue"]
    count = invoice_counts(sales_path, products, dates)
    history = []
    forecasts = {}
    for month, group in rows.groupby("month"):
        known = group.observed.to_numpy()
        base = np.maximum(0, group.d4_q0_alloc.to_numpy() - known)
        x, scale, week = predictors(cash, count, dates, month, base)
        np.testing.assert_allclose(week, known, atol=1e-4)
        actual = group.actual.to_numpy() - known
        if len(history) >= 3:
            old, y, size = (
                np.concatenate(parts) for parts in zip(*history, strict=True)
            )
            transform = np.maximum(
                0.2, np.quantile(old, 0.9, axis=0) - np.quantile(old, 0.1, axis=0)
            )
            tree = cKDTree(old / transform)
            distance, index = tree.query(x / transform, k=180, workers=2)
            for neighbors in (30, 80, 180):
                chosen = index[:, :neighbors]
                weights = (
                    size[chosen]
                    / np.maximum(1, size[chosen].mean(axis=1, keepdims=True))
                ) ** 0.5
                weights /= 0.18 + distance[:, :neighbors]
                correction = weighted_median(y[chosen], weights) * scale
                for gain in (0.35, 0.75, 1.15):
                    candidate = np.maximum(0, base + gain * correction)
                    candidate *= base.sum() / candidate.sum()
                    name = f"neighbors{neighbors}_gain{gain}"
                    forecasts.setdefault(name, np.full(len(rows), np.nan))[
                        group.index
                    ] = known + candidate
        history.append((x, np.clip((actual - base) / scale, -3, 3), scale))
    selection = rows.month.between("2011-03", "2011-05")
    for name, forecast in forecasts.items():
        rows[name] = forecast
        error = forecast - rows.actual
        print(
            name,
            *[
                (
                    100 * error[mask].abs().sum() / rows.actual[mask].sum(),
                    100 * error[mask].sum() / rows.actual[mask].sum(),
                )
                for mask in (selection, rows.month.gt("2011-05"))
            ],
        )
    rows.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "source", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
