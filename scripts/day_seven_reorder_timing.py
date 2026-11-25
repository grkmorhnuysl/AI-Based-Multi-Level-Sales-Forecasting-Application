"""Evaluate customer-product reorder timing at the seventh-day forecast cutoff."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from product_month_start_revenue import build_month, load_sales
from scipy.special import log_ndtr


def customer_visits(path, products):
    lines = pd.read_csv(
        path,
        usecols=["customer_id", "product_id", "sale_date", "revenue"],
        dtype={"customer_id": str, "product_id": str},
        parse_dates=["sale_date"],
    ).dropna(subset=["customer_id"])
    visits = (
        lines[lines.product_id.isin(products)]
        .groupby(["product_id", "customer_id", "sale_date"], as_index=False)
        .revenue.sum()
        .sort_values("sale_date", kind="stable")
    )
    visits["interval"] = (
        visits.groupby(["product_id", "customer_id"]).sale_date.diff().dt.days
    )
    visits["log_interval"] = np.log(visits.interval)
    return visits


def reorder_signal(visits, products, cutoff, end, scale):
    known = visits[
        visits.sale_date.lt(cutoff)
        & visits.sale_date.ge(cutoff - pd.Timedelta(days=365))
    ]
    histories = known.groupby(["product_id", "customer_id"]).agg(
        count=("sale_date", "size"),
        last=("sale_date", "max"),
        mean_gap=("log_interval", "mean"),
        gap_spread=("log_interval", "std"),
        typical_value=("revenue", "median"),
    )
    ready = histories[histories["count"].ge(3)].copy()
    if ready.empty:
        return np.zeros((len(products), 5))
    age = (cutoff - ready["last"]).dt.days.to_numpy()
    horizon = (end - cutoff).days
    mean = ready.mean_gap.to_numpy()
    spread = np.sqrt(
        (ready.gap_spread.to_numpy() ** 2 * (ready["count"] - 2) + 0.8**2 * 3)
        / (ready["count"] + 1)
    )
    old = (mean - np.log(np.maximum(age, 1))) / np.maximum(0.35, spread)
    future = (mean - np.log(age + horizon)) / np.maximum(0.35, spread)
    due = -np.expm1(np.minimum(0, log_ndtr(future) - log_ndtr(old)))
    typical = ready.typical_value.to_numpy()
    expected_interval = np.exp(mean)
    inactivity = np.exp(-np.maximum(0, age / expected_interval - 2) / 3)
    ready["due"] = due * inactivity
    ready["expected_value"] = ready.due * typical
    ready["repeat_value"] = ready.expected_value * (
        1 + np.minimum(3, np.maximum(0, horizon / expected_interval - 1)) / 2
    )
    ready["overdue_value"] = ready.expected_value * (age > expected_interval)
    product = ready.groupby(level="product_id")
    supply = (
        product[["due", "expected_value", "repeat_value", "overdue_value"]]
        .sum()
        .reindex(products, fill_value=0)
    )
    number = product.size().reindex(products, fill_value=0)
    return np.column_stack(
        [
            np.log1p(number),
            np.log1p(supply.due),
            supply[["expected_value", "repeat_value", "overdue_value"]].to_numpy()
            / scale[:, None],
        ]
    )


def repeat_revenue(visits, products, cutoff, end):
    keys = ["product_id", "customer_id"]
    known = visits[
        visits.sale_date.lt(cutoff)
        & visits.sale_date.ge(cutoff - pd.Timedelta(days=365))
    ]
    frequency = known.groupby(keys).size()
    eligible = frequency[frequency.ge(3)].index
    later = visits[visits.sale_date.ge(cutoff) & visits.sale_date.lt(end)]
    repeated = later[pd.MultiIndex.from_frame(later[keys]).isin(eligible)]
    return (
        repeated.groupby("product_id")
        .revenue.sum()
        .reindex(products, fill_value=0)
        .to_numpy()
    )


def evaluate(sales_path, source, output, split_repeat=False):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    visits = customer_visits(sales_path, products)
    history = []
    predictions = {}
    for month in pd.period_range("2010-02", rows.month.max(), freq="M"):
        issue = dates.get_loc(month.start_time)
        common, scale, observed, actual = build_month(sales, dates, issue, 7)
        cutoff = month.start_time + pd.Timedelta(days=7)
        end = (month + 1).start_time
        signals = reorder_signal(visits, products, cutoff, end, scale)
        features = np.column_stack([common, signals])
        parts = actual[:, None]
        if split_repeat:
            repeat = repeat_revenue(visits, products, cutoff, end)
            parts = np.column_stack([repeat, np.maximum(0, actual - repeat)])
        current = rows.month.eq(str(month))
        if current.any():
            np.testing.assert_allclose(
                observed + actual, rows.loc[current, "actual"], atol=1e-4
            )
            fit, weight, target = [
                np.concatenate(values) for values in zip(*history, strict=True)
            ]
            baseline = rows.loc[current, "forecast"].to_numpy() - observed
            alternate = rows.loc[current, "d4_q0_alloc"].to_numpy() - observed
            for include in (False, True):
                width = features.shape[1] if include else common.shape[1]
                params = {
                    "objective": "reg:squarederror",
                    "max_depth": 4,
                    "eta": 0.055,
                    "nthread": 3,
                    "seed": 42,
                    "min_child_weight": 300,
                }
                future = xgb.DMatrix(features[:, :width], nthread=3)
                raw = np.zeros(len(products))
                for response in target.T:
                    train = xgb.DMatrix(
                        fit[:, :width],
                        label=np.log1p(response),
                        weight=weight,
                        nthread=3,
                    )
                    model = xgb.train(params, train, 110)
                    raw += np.maximum(0, np.expm1(model.predict(future))) * scale
                normalized = raw * baseline.sum() / raw.sum()
                for tag, value in (
                    ("raw", raw),
                    ("allocated", normalized),
                    ("blend", (normalized + alternate) / 2),
                ):
                    name = f"reorder{include}_{tag}"
                    predictions.setdefault(name, np.empty(len(rows)))[current] = (
                        observed + value
                    )
            print(month, flush=True)
        history.append((features, scale, parts / scale[:, None]))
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
    parser.add_argument("--split-repeat", action="store_true")
    evaluate(**vars(parser.parse_args()))
