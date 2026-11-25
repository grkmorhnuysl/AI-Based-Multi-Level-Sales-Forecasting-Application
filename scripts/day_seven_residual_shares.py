"""Learn residual product-share changes from comparable closed months."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_conditional_shares import (
    analog_month_weights,
    conditional_shape,
    month_shapes,
)
from product_month_start_revenue import load_sales


def evaluate(sales_path, source, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    cash = load_sales(sales_path, products, dates)["revenue"]
    history = []
    forecasts = {}
    for month, group in rows.groupby("month"):
        start = dates.get_loc(pd.Timestamp(month + "-01"))
        end = start + pd.Period(month).days_in_month
        features, _, weights, known, actual = month_shapes(cash, start, end)
        np.testing.assert_allclose(known, group.observed, atol=1e-4)
        np.testing.assert_allclose(known + actual, group.actual, atol=1e-4)
        anchor = np.maximum(0.1, group.d4_q0_alloc.to_numpy() - known)
        share = anchor / anchor.sum()
        scale = np.maximum(20, anchor)
        # Normalize training labels to each closed month's own total so that
        # the target measures misallocation rather than the aggregate error.
        target = np.log1p(actual / scale) - np.log1p(share * actual.sum() / scale)
        features = np.column_stack(
            [features, np.log1p(known / scale), np.log1p(anchor)]
        )
        high = weights[:, 0] >= np.quantile(weights[:, 0], 0.8)
        groups = [known == 0, (known > 0) & ~high, (known > 0) & high]
        if len(history) >= 3:
            for ridge in (0.1, 0.75):
                for analog in (False, True):
                    shift = np.zeros(len(products))
                    for mask in groups:
                        if not mask.any():
                            continue
                        subset = [(x[mask], y[mask]) for x, y in history]
                        volume = weights[mask]
                        volume /= np.linalg.norm(volume)
                        recency = (
                            analog_month_weights(subset, features[mask], volume)
                            if analog
                            else None
                        )
                        shift[mask] = conditional_shape(
                            subset, features[mask], volume, ridge, recency
                        )
                    for gain in (0.5, 1, 1.5):
                        remaining = share * np.exp(np.clip(shift * gain, -0.55, 0.55))
                        total = (group.forecast.to_numpy() - known).sum()
                        tag = f"residual_r{ridge}_analog{analog}_g{gain}"
                        forecasts.setdefault(tag, np.full(len(rows), np.nan))[
                            group.index
                        ] = known + remaining * total / remaining.sum()
        history.append((features, target))
    selection = rows.month.between("2011-03", "2011-05")
    for tag, forecast in forecasts.items():
        rows[tag] = forecast
        error = forecast - rows.actual
        print(
            tag,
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
    for field in ("sales_path", "source", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
