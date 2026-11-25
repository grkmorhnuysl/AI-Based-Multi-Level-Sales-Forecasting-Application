"""Measure whether newly active buyers improve product forecasts at day seven."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from product_month_start_revenue import build_month, load_sales


def customer_activity(lines, products, month, scale):
    start = month.start_time
    cut = start + pd.Timedelta(days=7)
    previous = lines[
        lines.sale_date.ge(start - pd.Timedelta(days=84)) & lines.sale_date.lt(start)
    ]
    initial = lines[lines.sale_date.ge(start) & lines.sale_date.lt(cut)]
    pairs = pd.MultiIndex.from_frame(
        previous[["product_id", "customer_id"]].drop_duplicates()
    )
    current_keys = pd.MultiIndex.from_frame(initial[["product_id", "customer_id"]])
    newcomers = initial[~current_keys.isin(pairs)]
    columns = []
    for subset in (previous, initial, newcomers):
        grouped = subset.groupby("product_id")
        customers = grouped.customer_id.nunique().reindex(products, fill_value=0)
        revenue = grouped.revenue.sum().reindex(products, fill_value=0)
        columns.extend([np.log1p(customers), revenue.to_numpy() / scale])
    return np.column_stack(columns)


def inputs(sales_path, products):
    raw = pd.read_csv(
        sales_path,
        usecols=["sale_date", "product_id", "customer_id", "revenue"],
        dtype={"product_id": str, "customer_id": str},
        parse_dates=["sale_date"],
    )
    return raw[raw.product_id.isin(products)].dropna(subset=["customer_id"])


def evaluate(sales_path, source, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    raw = inputs(sales_path, products)
    history = []
    predictions = {}
    for month in pd.period_range("2010-02", rows.month.max(), freq="M"):
        start = dates.get_loc(month.start_time)
        features, scale, observed, actual = build_month(sales, dates, start, 7)
        enriched = np.column_stack(
            [features, customer_activity(raw, products, month, scale)]
        )
        current = rows.month.eq(str(month))
        if current.any():
            np.testing.assert_allclose(
                observed + actual, rows.loc[current, "actual"], atol=1e-4
            )
            fit, size, y = [
                np.concatenate(values) for values in zip(*history, strict=True)
            ]
            future = xgb.DMatrix(enriched, nthread=3)
            base = rows.loc[current, "forecast"].to_numpy() - observed
            anchor = rows.loc[current, "d4_q0_alloc"].to_numpy() - observed
            for depth in (2, 4):
                params = {
                    "objective": "reg:squarederror",
                    "max_depth": depth,
                    "eta": 0.05,
                    "nthread": 3,
                    "seed": 42,
                    "min_child_weight": 300,
                }
                model = xgb.train(
                    params,
                    xgb.DMatrix(fit, label=np.log1p(y), weight=size, nthread=3),
                    110,
                )
                raw_value = np.maximum(0, np.expm1(model.predict(future))) * scale
                allocated = raw_value * base.sum() / raw_value.sum()
                for label, forecast in (
                    ("raw", raw_value),
                    ("allocated", allocated),
                    ("blend", (allocated + anchor) / 2),
                ):
                    name = f"d{depth}_{label}"
                    predictions.setdefault(name, np.empty(len(rows)))[current] = (
                        observed + forecast
                    )
            print(month, flush=True)
        history.append((enriched, scale, actual / scale))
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
