"""Learn where actual revenue tends to fall in the range of day-seven forecasts."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from day_seven_expert_selector import load_panel
from product_month_start_revenue import build_month, load_sales


def inputs(frame, names, features, scale):
    known = frame.observed.to_numpy()
    predicted = np.maximum(0, frame[names].to_numpy() - known[:, None])
    lower, upper = np.min(predicted, axis=1), np.max(predicted, axis=1)
    width = upper - lower
    midpoint = predicted.mean(axis=1)
    center = np.column_stack(
        [
            features,
            np.log1p(midpoint / scale),
            np.log1p(width / scale),
            np.log1p(predicted / scale[:, None]),
        ]
    )
    return center, lower, width, known


def evaluate(sales_path, directory, output):
    rows, names = load_panel(directory)
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    history = []
    candidates = {}
    for month, frame in rows.groupby("month"):
        issue = dates.get_loc(pd.Timestamp(month + "-01"))
        common, scale, seen, actual = build_month(sales, dates, issue, 7)
        features, low, width, known = inputs(frame, names, common, scale)
        np.testing.assert_allclose(seen, known, atol=1e-4)
        np.testing.assert_allclose(seen + actual, frame.actual, atol=1e-4)
        if len(history) >= 3:
            old, weights, target = [
                np.concatenate(values) for values in zip(*history, strict=True)
            ]
            train = xgb.DMatrix(old, label=target, weight=weights, nthread=3)
            future = xgb.DMatrix(features, nthread=3)
            baseline = (frame.forecast.to_numpy() - known).sum()
            anchor = frame.d4_q0_alloc.to_numpy() - known
            for method, objective in (
                ("median", "reg:quantileerror"),
                ("mean", "reg:logistic"),
            ):
                params = {
                    "objective": objective,
                    "eta": 0.05,
                    "max_depth": 3,
                    "min_child_weight": 30,
                    "seed": 42,
                    "nthread": 3,
                }
                if method == "median":
                    params["quantile_alpha"] = 0.5
                model = xgb.train(params, train, 125)
                fraction = np.clip(model.predict(future), 0, 1)
                raw = low + width * fraction
                constrained = raw * baseline / raw.sum()
                for gain in (0.5, 1.0):
                    name = f"position_{method}_{gain}"
                    candidates.setdefault(name, np.full(len(rows), np.nan))[
                        frame.index
                    ] = known + gain * constrained + (1 - gain) * anchor
            print(month, flush=True)
        labels = np.clip(
            np.divide(
                actual - low, width, out=np.full(len(width), 0.5), where=width > 0
            ),
            0,
            1,
        )
        history.append((features, width, labels))
    select = rows.month.between("2011-03", "2011-05")
    for name, forecast in candidates.items():
        rows[name] = forecast
        error = forecast - rows.actual
        print(
            name,
            *[
                (
                    100 * error[mask].abs().sum() / rows.actual[mask].sum(),
                    100 * error[mask].sum() / rows.actual[mask].sum(),
                )
                for mask in (select, rows.month.gt("2011-05"))
            ],
        )
    rows.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("sales_path", "directory", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
