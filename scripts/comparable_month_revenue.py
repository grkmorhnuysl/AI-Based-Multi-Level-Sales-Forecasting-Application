"""Forecast remaining revenue from each product's comparable past month starts."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from product_month_start_revenue import build_month, load_sales


def weighted_median(values, weights):
    order = np.argsort(values, axis=0)
    sorted_weights = np.take_along_axis(weights, order, axis=0)
    crossing = np.argmax(
        sorted_weights.cumsum(axis=0) >= sorted_weights.sum(axis=0) / 2, axis=0
    )
    return np.take_along_axis(
        np.take_along_axis(values, order, axis=0), crossing[None, :], axis=0
    )[0]


def evaluate(sales_path, source):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    examples = (
        (month, build_month(sales, dates, dates.get_loc(month.start_time), 7))
        for month in pd.period_range("2010-02", rows.month.max(), freq="M")
    )
    history = []
    candidates = {}
    for month, (_, scale, observed, target) in examples:
        start = dates.get_loc(month.start_time)
        prior = sales["revenue"][:, start - 28 : start]
        state = np.array(
            [
                np.log1p(observed / scale),
                np.log1p(prior.sum(axis=1) / scale),
                (prior > 0).mean(axis=1),
            ]
        )
        current = rows.month == str(month)
        if current.any():
            previous, response = (
                np.stack(values) for values in zip(*history, strict=True)
            )
            distance = np.sqrt(((previous - state) ** 2).sum(axis=1))
            incumbent = rows.loc[current, "forecast"].to_numpy() - observed
            xgb = rows.loc[current, "d4_q0_alloc"].to_numpy() - observed
            for bandwidth in (0.15, 0.4, 1):
                age = np.arange(len(history) - 1, -1, -1)[:, None]
                weight = np.exp(-distance / bandwidth - age / 12)
                conditional = weighted_median(response, weight) * scale
                conditional *= incumbent.sum() / conditional.sum()
                for fraction in (0.25, 0.5, 0.75):
                    forecast = observed + xgb * (1 - fraction) + conditional * fraction
                    candidates.setdefault((bandwidth, fraction), np.empty(len(rows)))[
                        current
                    ] = forecast
        history.append((state, target / scale))
    selection = rows.month <= "2011-05"
    for key, forecast in candidates.items():
        error = forecast - rows.actual
        print(
            key,
            *[
                (
                    100 * error[mask].abs().sum() / rows.actual[mask].sum(),
                    100 * error[mask].sum() / rows.actual[mask].sum(),
                )
                for mask in (selection, ~selection)
            ],
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sales_path", type=Path)
    parser.add_argument("source", type=Path)
    evaluate(**vars(parser.parse_args()))
