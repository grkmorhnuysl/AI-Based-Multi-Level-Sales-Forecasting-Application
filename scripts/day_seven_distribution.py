"""Allocate the day-seven remaining total using conditional product quantiles."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from product_month_start_revenue import build_month, load_sales

ALPHAS = np.array([0.15, 0.3, 0.45, 0.55, 0.65, 0.75, 0.9, 0.97])


def mass_constrained_quantile(predictions, total):
    mass = predictions.sum(axis=0)
    upper = np.searchsorted(mass, total, side="right")
    if upper == 0 or upper == len(mass):
        values = predictions[:, 0 if upper == 0 else -1]
        if values.sum() <= 0:
            raise ValueError("The quantile forecast has no positive products")
        return values * total / values.sum()
    prop = (total - mass[upper - 1]) / (mass[upper] - mass[upper - 1])
    return (1 - prop) * predictions[:, upper - 1] + prop * predictions[:, upper]


def evaluate(sales_path, source, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    history = []
    forecasts = {}
    for month in pd.period_range("2010-02", rows.month.max(), freq="M"):
        start = dates.get_loc(month.start_time)
        x, scale, seen, actual = build_month(sales, dates, start, 7)
        current = rows.month.eq(str(month))
        if current.any():
            np.testing.assert_allclose(seen, rows.loc[current, "observed"], atol=1e-4)
            np.testing.assert_allclose(
                seen + actual, rows.loc[current, "actual"], atol=1e-4
            )
            old, sizes, target = [
                np.concatenate(parts) for parts in zip(*history, strict=True)
            ]
            anchor = rows.loc[current, "d4_q0_alloc"].to_numpy() - seen
            total = (rows.loc[current, "forecast"].to_numpy() - seen).sum()
            fit = xgb.QuantileDMatrix(
                old, label=target, weight=sizes, nthread=3, max_bin=96
            )
            future = xgb.QuantileDMatrix(x, ref=fit, nthread=3, max_bin=96)
            model = xgb.train(
                {
                    "objective": "reg:quantileerror",
                    "quantile_alpha": ALPHAS,
                    "max_depth": 4,
                    "eta": 0.055,
                    "min_child_weight": 300,
                    "nthread": 3,
                    "seed": 42,
                    "max_bin": 96,
                    "tree_method": "hist",
                },
                fit,
                110,
            )
            q = np.sort(np.maximum(0, model.predict(future)), axis=1) * scale[:, None]
            median = (q[:, 2] + q[:, 3]) / 2
            middle = q[:, 2:6].mean(axis=1)
            crowded = mass_constrained_quantile(q, total)
            estimated = {
                "normalized_median": median * total / median.sum(),
                "normalized_middle": middle * total / middle.sum(),
                "common_quantile": crowded,
            }
            for name, value in estimated.items():
                for blend in (0.5, 1):
                    tag = f"distribution_{name}_{blend}"
                    forecasts.setdefault(tag, np.empty(len(rows)))[current] = (
                        seen + blend * value + (1 - blend) * anchor
                    )
            print(month, flush=True)
        history.append((x, scale, actual / scale))
    selection = rows.month.le("2011-05")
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
                for mask in (selection, ~selection)
            ],
        )
    rows.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "source", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
