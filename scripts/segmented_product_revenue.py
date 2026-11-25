"""Compare segmented seasonal product forecasts using closed invoice months."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def evaluate(sales, selection, control):
    rows = pd.concat(
        [pd.read_csv(p, dtype={"product": str}) for p in (selection, control)]
    )
    rows = rows.sort_values(["month", "product"], ignore_index=True)
    products = sorted(rows["product"].unique())
    frame = pd.read_csv(
        sales,
        usecols=["sale_date", "product_id", "country", "customer_id", "revenue"],
        dtype={"product_id": str, "customer_id": str},
    )
    frame = frame[frame.product_id.isin(products)].copy()
    frame["month"] = frame.sale_date.str[:7]
    frame["segment"] = np.select(
        [frame.customer_id.isna(), frame.country.ne("United Kingdom")],
        ["anonymous", "international"],
        default="domestic",
    )
    panel = frame.groupby(["month", "segment", "product_id"]).revenue.sum()
    segments = sorted(frame.segment.unique())
    months = sorted(frame.month.unique())
    index = pd.MultiIndex.from_product([months, segments, products])
    sales_cube = (
        panel.reindex(index, fill_value=0)
        .to_numpy()
        .reshape(len(months), len(segments), len(products))
    )
    reference = rows.forecast_units.to_numpy() / 10000
    actual = rows.actual_units.to_numpy() / 10000
    selection_mask = rows.month <= "2011-05"
    forecasts = {}
    for month, group in rows.groupby("month"):
        history = sales_cube[: months.index(month)]
        np.testing.assert_allclose(
            sales_cube[months.index(month)].sum(axis=0),
            actual[group.index],
            atol=0.0001,
        )
        annual = history[-12]
        for window in (2, 4, 8):
            recent = history[-window:].mean(axis=0)
            segment_total = recent.sum(axis=1, keepdims=True)
            typical = history[-12:-9].mean(axis=0)
            seasonal_total = (annual.sum(axis=1, keepdims=True) + 500) / (
                typical.sum(axis=1, keepdims=True) + 500
            )
            for shrinkage in (100, 1000):
                relative = (annual + shrinkage * seasonal_total) / (typical + shrinkage)
                for power in (0, 0.5, 1):
                    adjusted = recent * np.clip(relative, 0.1, 10) ** power
                    total = segment_total * seasonal_total**0.5
                    composition = adjusted / np.maximum(
                        1, adjusted.sum(axis=1, keepdims=True)
                    )
                    name = (window, shrinkage, power)
                    forecasts.setdefault(name, np.empty(len(rows)))[group.index] = (
                        total * composition
                    ).sum(axis=0)
    results = []
    for name, raw in forecasts.items():
        for blend in (0.25, 0.5, 0.75, 1):
            pred = reference.copy()
            for _, group in rows.groupby("month"):
                idx = group.index
                normalized = raw[idx] * reference[idx].sum() / raw[idx].sum()
                pred[idx] = (1 - blend) * reference[idx] + blend * normalized
            error = pred - actual
            val = 100 * abs(error[selection_mask]).sum() / actual[selection_mask].sum()
            ctl = (
                100 * abs(error[~selection_mask]).sum() / actual[~selection_mask].sum()
            )
            results.append((val, ctl, name, blend))
    print("selection ranked", sorted(results)[:5])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("sales", "selection", "control"):
        parser.add_argument(arg, type=Path)
    evaluate(**vars(parser.parse_args()))
