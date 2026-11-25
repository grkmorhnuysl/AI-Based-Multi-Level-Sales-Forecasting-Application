"""Evaluate robust sales velocity after the first seven days of each month."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from product_month_start_revenue import build_month, load_sales


def robust_features(revenue, start, scale):
    cut = start + 7
    history = revenue[:, max(0, start - 84) : start]
    # Keep intermittent products from getting a zero cap simply due to inactive days.
    sales_limit = np.maximum(25, np.quantile(history, 0.85, axis=1))
    columns = [np.log1p(sales_limit)]
    for left, right in (
        (start, cut),
        (start - 7, start),
        (start - 14, start),
        (start - 28, start),
        (start - 56, start),
        (start - 84, start),
    ):
        window = revenue[:, max(0, left) : right]
        capped = np.minimum(window, sales_limit[:, None])
        ordinary = capped.sum(axis=1)
        excess = (window - capped).sum(axis=1)
        columns.extend([ordinary / scale, excess / scale, (window > 0).mean(axis=1)])
    prior_regular = np.minimum(history, sales_limit[:, None])
    regular_velocity = prior_regular.mean(axis=1)
    recent_regular = np.minimum(revenue[:, start:cut], sales_limit[:, None]).mean(
        axis=1
    )
    columns.append(np.log((recent_regular + 1) / (regular_velocity + 1)))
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
    history = []
    predictions = {}
    for month in pd.period_range("2010-02", rows.month.max(), freq="M"):
        begin = dates.get_loc(month.start_time)
        baseline_features, scale, observed, remaining = build_month(
            sales, dates, begin, 7
        )
        robust = robust_features(sales["revenue"], begin, scale)
        features = np.column_stack([baseline_features, robust])
        current = rows.month.eq(str(month))
        if current.any():
            x, weight, target = [
                np.concatenate(group) for group in zip(*history, strict=True)
            ]
            np.testing.assert_allclose(
                observed + remaining, rows.loc[current, "actual"], atol=1e-4
            )
            base = rows.loc[current, "forecast"].to_numpy() - observed
            anchor = rows.loc[current, "d4_q0_alloc"].to_numpy() - observed
            for depth in (2, 4):
                for robust_only in (False, True):
                    width = robust.shape[1] if robust_only else features.shape[1]
                    fit = xgb.DMatrix(
                        x[:, -width:], label=np.log1p(target), weight=weight, nthread=3
                    )
                    model = xgb.train(
                        {
                            "objective": "reg:squarederror",
                            "max_depth": depth,
                            "eta": 0.05,
                            "min_child_weight": 300,
                            "seed": 42,
                            "nthread": 3,
                        },
                        fit,
                        120,
                    )
                    raw = scale * np.maximum(
                        0,
                        np.expm1(
                            model.predict(xgb.DMatrix(features[:, -width:], nthread=3))
                        ),
                    )
                    allocated = raw * base.sum() / raw.sum()
                    for method, value in (
                        ("raw", raw),
                        ("allocated", allocated),
                        ("blend", (allocated + anchor) / 2),
                    ):
                        name = f"depth{depth}_robust{robust_only}_{method}"
                        predictions.setdefault(name, np.empty(len(rows)))[current] = (
                            observed + value
                        )
            print(month, flush=True)
        history.append((features, scale, remaining / scale))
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
