"""Allocate the calibrated remainder with conditional quantiles of product errors."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from day_seven_distribution import ALPHAS, mass_constrained_quantile
from day_seven_forecast_increment import KEYS
from product_month_start_revenue import build_month, load_sales

INPUTS = {
    "invoice-sessions": "session_",
    "surprise": "surprise_",
    "buyer-tiers": "buyer_tier_",
    "stock-movements": "stock_move_",
}


def read_features(directory):
    rows = pd.read_csv(directory / "product-month-start.csv", dtype={"product": str})
    columns = []
    for name, prefix in INPUTS.items():
        extra = pd.read_csv(
            directory / f"day-seven-{name}.csv",
            dtype={"product": str},
            usecols=lambda field, prefix=prefix: (
                field in KEYS or field.startswith(prefix)
            ),
        )
        columns.extend(name for name in extra if name not in KEYS)
        rows = rows.merge(extra, on=KEYS, validate="one_to_one", how="left")
    if not np.isfinite(rows[columns]).all().all():
        raise ValueError("Expected product features for every original row")
    return rows.sort_values(KEYS, ignore_index=True), columns


def fit_quantiles(historical, weights, labels, future):
    training = xgb.QuantileDMatrix(
        historical, label=labels, weight=weights, nthread=3, max_bin=96
    )
    scoring = xgb.QuantileDMatrix(future, ref=training, nthread=3, max_bin=96)
    estimator = xgb.train(
        {
            "objective": "reg:quantileerror",
            "quantile_alpha": ALPHAS,
            "max_depth": 3,
            "eta": 0.055,
            "min_child_weight": 300,
            "nthread": 3,
            "seed": 42,
            "max_bin": 96,
            "tree_method": "hist",
        },
        training,
        100,
    )
    return np.sort(estimator.predict(scoring), axis=1)


def allocation(quantiles, anchor, scale, target_type, method):
    amount = quantiles * scale[:, None]
    if target_type == "residual":
        amount += anchor[:, None]
    amount = np.maximum(amount, 0)
    total = anchor.sum()
    if method == "common":
        return mass_constrained_quantile(amount, total)
    median = amount[:, 2:4].mean(axis=1)
    if median.sum() <= 0:
        raise ValueError("Expected positive revenue mass from the medians")
    return median * total / median.sum()


def calibrate(quantiles, groups, history):
    if not history:
        return quantiles
    old_groups, below = map(np.concatenate, zip(*history, strict=True))
    values = quantiles.copy()
    for group in (False, True):
        observations = below[old_groups == group]
        cumulative = (observations.sum(axis=0) + 500 * ALPHAS) / (
            len(observations) + 500
        )
        point = np.interp(ALPHAS, cumulative, np.arange(len(ALPHAS)))
        lower = np.floor(point).astype(int)
        upper = np.ceil(point).astype(int)
        fraction = point - lower
        subset = quantiles[groups == group]
        values[groups == group] = (1 - fraction) * subset[:, lower] + fraction * subset[
            :, upper
        ]
    return values


def evaluate(
    directory,
    sales_path,
    incumbent_path,
    output,
    calibrate_levels=False,
    high_volume_only=False,
):
    panel, extra = read_features(directory)
    old = pd.read_csv(
        incumbent_path, dtype={"product": str}, usecols=KEYS + ["forecast"]
    )
    panel = panel.merge(
        old.rename(columns={"forecast": "incumbent"}),
        on=KEYS,
        how="left",
        validate="one_to_one",
    )
    products = panel["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(panel.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    forecasts = {
        ("anchor", "anchor", 0): panel.incumbent.fillna(panel.d4_q0_alloc).to_numpy()
    }
    past = []
    coverage = {name: [] for name in ("level", "residual")}
    for month, rows in panel.groupby("month"):
        start = dates.get_loc(pd.Timestamp(f"{month}-01"))
        common, scale, seen, target = build_month(sales, dates, start, 7)
        np.testing.assert_allclose(seen, rows.observed, atol=1e-4)
        np.testing.assert_allclose(seen + target, rows.actual, atol=1e-4)
        fitted_base = rows.d4_q0_alloc.to_numpy() - seen
        anchor = rows.incumbent.fillna(rows.d4_q0_alloc).to_numpy() - seen
        rank = pd.Series(fitted_base).rank(pct=True).gt(0.8).to_numpy()
        eligible = rank if high_volume_only else np.ones(len(rows), dtype=bool)
        features = np.column_stack([common, np.log1p(fitted_base / scale), rows[extra]])
        if len(past) >= 3:
            x, examples, direct, residual = map(np.concatenate, zip(*past, strict=True))
            for name, labels in (("level", direct), ("residual", residual)):
                quantiles = fit_quantiles(x, examples, labels, features)
                if calibrate_levels:
                    raw_quantiles = quantiles
                    quantiles = calibrate(raw_quantiles, rank, coverage[name])
                    target_value = (
                        (target - fitted_base) / scale
                        if name == "residual"
                        else target / scale
                    )
                    coverage[name].append(
                        (rank, target_value[:, None] <= raw_quantiles)
                    )
                for method in ("common", "median"):
                    proposed = anchor.copy()
                    proposed[eligible] = allocation(
                        quantiles[eligible],
                        anchor[eligible],
                        scale[eligible],
                        name,
                        method,
                    )
                    for gain in (0.25, 0.5, 0.75):
                        output_column = forecasts.setdefault(
                            (name, method, gain), np.full(len(panel), np.nan)
                        )
                        output_column[rows.index] = (
                            seen + (1 - gain) * anchor + gain * proposed
                        )
            print(month, flush=True)
        past.append((features, scale, target / scale, (target - fitted_base) / scale))

    selection = panel.month.between("2011-03", "2011-05")
    actual = panel.loc[selection, "actual"].to_numpy()
    scores = {
        name: np.abs(values[selection] - actual).sum()
        for name, values in forecasts.items()
    }
    best = min(scores, key=scores.get)
    for name, score in scores.items():
        print(name, "March-May WAPE", 100 * score / actual.sum())
    print("Chosen before control:", best)
    control = panel.month.gt("2011-05")
    panel.loc[control, KEYS + ["observed", "actual"]].assign(
        forecast=forecasts[best][control]
    ).to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("directory", "sales_path", "incumbent_path", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument(
        "--calibrate-levels",
        action="store_true",
        help="Calibrate quantile coverage using only earlier target months",
    )
    parser.add_argument(
        "--high-volume-only",
        action="store_true",
        help="Reallocate only among products with the highest expected revenue",
    )
    evaluate(**vars(parser.parse_args()))
