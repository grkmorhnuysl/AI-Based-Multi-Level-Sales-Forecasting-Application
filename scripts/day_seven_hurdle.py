"""Backtest separate sale probability and positive revenue after day seven."""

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
        issue = dates.get_loc(month.start_time)
        features, scale, observed, remaining = build_month(sales, dates, issue, 7)
        current = rows.month.eq(str(month))
        if current.any():
            np.testing.assert_allclose(
                observed, rows.loc[current, "observed"], atol=1e-4
            )
            np.testing.assert_allclose(
                observed + remaining, rows.loc[current, "actual"], atol=1e-4
            )
            x, weight, target = [
                np.concatenate(values) for values in zip(*history, strict=True)
            ]
            positive = target > 0
            inputs = xgb.DMatrix(features, nthread=3)
            params = {
                "max_depth": 4,
                "eta": 0.055,
                "min_child_weight": 300,
                "nthread": 3,
                "seed": 42,
            }
            activity = xgb.train(
                {**params, "objective": "binary:logistic"},
                xgb.DMatrix(x, label=positive, weight=np.sqrt(weight), nthread=3),
                110,
            )
            probability = activity.predict(inputs)
            conditional = xgb.train(
                {**params, "objective": "reg:squarederror"},
                xgb.DMatrix(
                    x[positive],
                    label=np.log1p(target[positive]),
                    weight=weight[positive],
                    nthread=3,
                ),
                110,
            )
            positive_value = scale * np.maximum(
                0, np.expm1(conditional.predict(inputs))
            )
            direct = xgb.train(
                {**params, "objective": "reg:squarederror"},
                xgb.DMatrix(x, label=np.log1p(target), weight=weight, nthread=3),
                110,
            )
            direct_value = scale * np.maximum(0, np.expm1(direct.predict(inputs)))
            baseline = rows.loc[current, "forecast"].to_numpy() - observed
            anchor = rows.loc[current, "d4_q0_alloc"].to_numpy() - observed
            candidates = {"direct": direct_value}
            for power in (0.5, 1, 1.5):
                candidates[f"hurdle{power}"] = positive_value * probability**power
            for name, value in candidates.items():
                allocated = value * baseline.sum() / value.sum()
                for label, forecast in (
                    ("allocated", allocated),
                    ("blend", (allocated + anchor) / 2),
                ):
                    tag = f"{name}_{label}"
                    predictions.setdefault(tag, np.empty(len(rows)))[current] = (
                        observed + forecast
                    )
            rows.loc[current, "sale_probability"] = probability
            rows.loc[current, "positive_value"] = positive_value
            print(month, flush=True)
        history.append((features, scale, remaining / scale))
    select = rows.month.le("2011-05")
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
                for mask in (select, ~select)
            ],
        )
    rows.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("sales_path", "source", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
