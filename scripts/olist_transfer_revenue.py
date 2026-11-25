"""Measure transfer from Olist delivery histories to UCI monthly product forecasts."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from olist_delivery_revenue import DELIVERED, build_example, load
from product_month_start_revenue import load_sales


def training_matrix(examples):
    features, weights, targets = (
        np.concatenate(values) for values in zip(*examples, strict=True)
    )
    return xgb.DMatrix(
        features, label=np.log1p(targets), weight=weights / weights.mean(), nthread=2
    )


def retail_example(daily, dates, month):
    start = dates.get_loc(month.start_time)
    cutoff = start + 7
    end = start + month.days_in_month
    observed = daily[:, start:cutoff].sum(axis=1)
    recent = [
        daily[:, max(0, cutoff - days) : cutoff].sum(axis=1) * 28 / days
        for days in (28, 56, 84)
    ]
    scale = np.maximum(5, recent[-1])
    features = np.column_stack(
        [np.log1p(scale), observed / scale, *(values / scale for values in recent)]
    )
    return features, scale, observed, daily[:, cutoff:end].sum(axis=1)


def evaluate(directory, sales, refresh, output):
    # Olist June 2017 closes before the Olist cohort and pretraining are frozen.
    olist = load(directory)
    training = olist[olist[DELIVERED].lt("2017-07-01")]
    olist_products = training.groupby("product_id").price.sum().nlargest(500).index
    external = []
    for month in pd.period_range("2017-02", "2017-06", freq="M"):
        features, _, scale, observed, actual, _ = build_example(
            olist, olist_products, month
        )
        external.append((features, scale, (actual - observed) / scale))
    params = {
        "objective": "reg:squarederror",
        "eta": 0.05,
        "max_depth": 3,
        "nthread": 2,
        "seed": 42,
    }
    # Discard the currency-specific scale feature for both model families.
    external = [
        (features[:, 1:], scale, target) for features, scale, target in external
    ]
    pretrained = xgb.train(params, training_matrix(external), 50)
    rows = pd.read_csv(refresh, dtype={"product": str})
    rows = rows[rows.observed_days.eq(7)].sort_values(
        ["month", "product"], ignore_index=True
    )
    products = sorted(rows["product"].unique())
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    daily = load_sales(sales, products, dates)["revenue"]
    history = []
    for month in pd.period_range("2010-02", rows.month.max(), freq="M"):
        features, scale, observed, target = retail_example(daily, dates, month)
        current = rows.month.eq(str(month))
        if current.any():
            np.testing.assert_allclose(
                observed + target, rows.loc[current, "actual"], atol=1e-4
            )
            matrix = training_matrix(history)
            inputs = xgb.DMatrix(features[:, 1:], nthread=2)
            base = rows.loc[current, "forecast"].to_numpy() - observed
            for name, rounds, initial in (
                ("retail_only", 125, None),
                ("transfer", 75, pretrained),
            ):
                model = xgb.train(params, matrix, rounds, xgb_model=initial)
                raw = np.maximum(0, np.expm1(model.predict(inputs))) * scale
                rows.loc[current, name] = observed + raw
                rows.loc[current, name + "_allocated"] = (
                    observed + raw * base.sum() / raw.sum()
                )
        history.append((features[:, 1:], scale, target / scale))
    selection = rows.month.le("2011-05")
    for col in (
        "forecast",
        "retail_only",
        "transfer",
        "retail_only_allocated",
        "transfer_allocated",
    ):
        error = rows[col] - rows.actual
        print(
            col,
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
    for name in ("directory", "sales", "refresh", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
