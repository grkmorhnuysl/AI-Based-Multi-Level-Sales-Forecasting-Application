"""Measure recent-month adaptation in seventh-day revenue forecasts."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from product_month_start_revenue import build_month, load_sales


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
    for month in pd.period_range("2010-02", rows.month.max(), freq="M"):
        start = dates.get_loc(month.start_time)
        features, scale, known, actual = build_month(sales, dates, start, 7)
        current = rows.month.eq(str(month))
        if current.any():
            np.testing.assert_allclose(
                known + actual, rows.loc[current, "actual"], atol=1e-4
            )
            base = rows.loc[current, "forecast"].to_numpy() - known
            alternative = rows.loc[current, "d4_q0_alloc"].to_numpy() - known
            train_x, sizes, target = [
                np.concatenate(block) for block in zip(*history, strict=True)
            ]
            age = np.repeat(np.arange(len(history) - 1, -1, -1), len(products))
            future = xgb.DMatrix(features, nthread=3)
            for half_life in (2, 4, 8):
                weight = sizes * 0.5 ** (age / half_life)
                for depth in (2, 4):
                    params = {
                        "objective": "reg:squarederror",
                        "max_depth": depth,
                        "eta": 0.05,
                        "nthread": 3,
                        "seed": 42,
                        "min_child_weight": 400,
                        "subsample": 0.85,
                    }
                    fit = xgb.DMatrix(
                        train_x, label=np.log1p(target), weight=weight, nthread=3
                    )
                    model = xgb.train(params, fit, 115)
                    raw = np.maximum(0, np.expm1(model.predict(future))) * scale
                    allocated = raw * base.sum() / raw.sum()
                    for kind, pred in (
                        ("raw", raw),
                        ("allocated", allocated),
                        ("blend", (allocated + alternative) / 2),
                    ):
                        label = f"h{half_life}_d{depth}_{kind}"
                        predictions.setdefault(label, np.empty(len(rows)))[current] = (
                            known + pred
                        )
            print(month, flush=True)
        history.append((features, scale, actual / scale))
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
    evaluate(**vars(parser.parse_args()))
