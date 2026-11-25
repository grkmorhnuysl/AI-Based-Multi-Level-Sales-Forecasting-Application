"""Evaluate the invoice-rate estimate as a feature in a matched boosting comparison."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from product_month_start_revenue import build_month, load_sales

RATE_COLUMNS = [
    "h14_season0_raw",
    "h14_season0.5_raw",
    "h28_season0_raw",
    "h28_season0.5_raw",
    "h56_season0_raw",
    "h56_season0.5_raw",
]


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
    predictions = {}
    for month, group in rows.groupby("month"):
        start = dates.get_loc(pd.Timestamp(month + "-01"))
        common, scale, observed, actual = build_month(sales, dates, start, 7)
        rates = (group[RATE_COLUMNS].to_numpy() - observed[:, None]) / scale[:, None]
        features = np.column_stack([common, rates])
        if len(history) >= 3:
            train_x, weight, target = [
                np.concatenate(part) for part in zip(*history, strict=True)
            ]
            np.testing.assert_allclose(observed + actual, group.actual, atol=1e-4)
            baseline = group.forecast.to_numpy() - observed
            anchor = group.d4_q0_alloc.to_numpy() - observed
            for include in (False, True):
                count = features.shape[1] if include else common.shape[1]
                model = xgb.train(
                    {
                        "objective": "reg:squarederror",
                        "max_depth": 4,
                        "eta": 0.055,
                        "min_child_weight": 300,
                        "nthread": 3,
                        "seed": 42,
                    },
                    xgb.DMatrix(
                        train_x[:, :count],
                        label=np.log1p(target),
                        weight=weight,
                        nthread=3,
                    ),
                    110,
                )
                pred = (
                    np.maximum(
                        0,
                        np.expm1(
                            model.predict(xgb.DMatrix(features[:, :count], nthread=3))
                        ),
                    )
                    * scale
                )
                normalized = pred * baseline.sum() / pred.sum()
                for tag, remaining in (
                    ("raw", pred),
                    ("allocated", normalized),
                    ("blend", (anchor + normalized) / 2),
                ):
                    name = f"rates{include}_{tag}"
                    predictions.setdefault(name, np.full(len(rows), np.nan))[
                        group.index
                    ] = observed + remaining
            print(month, flush=True)
        history.append((features, scale, actual / scale))
    selection = rows.month.between("2011-03", "2011-05")
    for key, forecast in predictions.items():
        rows[key] = forecast
        error = forecast - rows.actual
        print(
            key,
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
