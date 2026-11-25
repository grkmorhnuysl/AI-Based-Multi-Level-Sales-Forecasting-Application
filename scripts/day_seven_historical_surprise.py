"""Compare recent sales with each product's own historical forecast origins."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from product_month_start_revenue import load_sales


def surprise_features(values, cut):
    cash = np.column_stack([np.zeros(len(values)), np.cumsum(values[:, :cut], axis=1)])
    columns = []
    for window in (7, 14, 28):
        # Every historical response closes no later than the current feature window starts.
        endpoints = np.arange(cut - window - 21, max(56 + window - 1, cut - 365), -7)
        reference = (
            cash[:, endpoints - window] - cash[:, endpoints - window - 56]
        ) / 56
        current_rate = (cash[:, cut - window] - cash[:, cut - window - 56]) / 56
        prior = np.log1p(
            (cash[:, endpoints] - cash[:, endpoints - window])
            / (10 + window * reference)
        )
        current = np.log1p(
            (cash[:, cut] - cash[:, cut - window]) / (10 + window * current_rate)
        )
        distance = abs(prior - current[:, None])
        same = distance < 1e-8
        rank = ((prior < current[:, None]) & ~same).mean(axis=1) + 0.5 * same.mean(
            axis=1
        )
        nearby = np.argpartition(distance, 5, axis=1)[:, :6]
        outcome = (cash[:, endpoints + 21] - cash[:, endpoints]) / (10 + 21 * reference)
        similar = np.take_along_axis(outcome, nearby, axis=1)
        columns.extend(
            [
                rank,
                current - np.median(prior, axis=1),
                np.log1p(np.median(similar, axis=1)),
            ]
        )
    return np.column_stack(columns)


def evaluate(sales_path, source, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    data = np.empty((len(rows), 18))
    for month, panel in rows.groupby("month"):
        start = dates.get_loc(pd.Timestamp(month + "-01"))
        cut = start + 7
        np.testing.assert_allclose(
            sales["revenue"][:, start:cut].sum(axis=1), panel.observed, atol=1e-4
        )
        data[panel.index] = np.column_stack(
            [
                surprise_features(sales[measure], cut)
                for measure in ("revenue", "quantity")
            ]
        )
    for index, values in enumerate(data.T):
        rows[f"surprise_{index}"] = values
    rows.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "source", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
