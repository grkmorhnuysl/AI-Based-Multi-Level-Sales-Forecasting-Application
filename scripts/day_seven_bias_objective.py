"""Learn product corrections with a smooth absolute-error and aggregate-bias objective."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from product_month_start_revenue import build_month, load_sales


def objective(scales, months, penalty):
    weights = scales / scales.mean()
    month_weights = np.bincount(months, weights=weights)

    def loss(prediction, matrix):
        error = prediction - matrix.get_label()
        denominator = np.hypot(error, 0.25)
        shift = np.bincount(months, weights=weights * error) / month_weights
        gradient = weights * (error / denominator + penalty * shift[months])
        curvature = weights * (0.25**2 / denominator**3 + penalty)
        return gradient, curvature

    return loss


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
        issue = dates.get_loc(pd.Timestamp(month + "-01"))
        features, scale, known, actual = build_month(sales, dates, issue, 7)
        current = group.index
        raw_base = group.forecast.to_numpy() - known
        learned = group.d4_q0_alloc.to_numpy() - known
        base = (raw_base + learned) / 2
        scale = np.maximum(20, (scale + base) / 2)
        features = np.column_stack(
            [features, base / scale, learned / scale, raw_base / scale]
        )
        np.testing.assert_allclose(known + actual, group.actual, atol=1e-4)
        if len(history) >= 3:
            fit_features, fit_scale, residual = [
                np.concatenate(item) for item in zip(*history, strict=True)
            ]
            months = np.repeat(np.arange(len(history)), len(products))
            fit = xgb.DMatrix(fit_features, label=residual, nthread=3)
            future = xgb.DMatrix(features, nthread=3)
            params = {
                "max_depth": 3,
                "min_child_weight": 30,
                "eta": 0.04,
                "base_score": 0,
                "nthread": 3,
                "seed": 42,
            }
            for penalty in (0.15, 0.5, 1.5):
                model = xgb.train(
                    params, fit, 100, obj=objective(fit_scale, months, penalty)
                )
                correction = model.predict(future) * scale
                for strength in (0.5, 1):
                    adjusted = np.maximum(0, base + strength * correction)
                    label = f"p{penalty}_s{strength}"
                    predictions.setdefault(label, np.full(len(rows), np.nan))[
                        current
                    ] = known + adjusted
            print(month, flush=True)
        history.append((features, scale, (actual - base) / scale))
    selection = rows.month.between("2011-03", "2011-05")
    control = rows.month.gt("2011-05")
    for name, pred in predictions.items():
        rows[name] = pred
        error = pred - rows.actual
        print(
            name,
            *[
                (
                    100 * error[mask].abs().sum() / rows.actual[mask].sum(),
                    100 * error[mask].sum() / rows.actual[mask].sum(),
                )
                for mask in (selection, control)
            ],
        )
    rows.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "source", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
