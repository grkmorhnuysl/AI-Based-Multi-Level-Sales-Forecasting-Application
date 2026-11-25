"""Forecast day-seven remaining monthly value separately by customer sales channel."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from product_month_start_revenue import build_month, load_sales


def channels(path, products, dates):
    frame = pd.read_csv(
        path,
        usecols=["sale_date", "product_id", "country", "customer_id", "revenue"],
        dtype={"product_id": str, "customer_id": str},
    )
    frame = frame[frame.product_id.isin(products)].copy()
    frame["channel"] = np.select(
        [frame.customer_id.isna(), frame.country.eq("United Kingdom")],
        ["anonymous", "domestic"],
        default="international",
    )
    return [
        group.groupby(["product_id", "sale_date"])
        .revenue.sum()
        .unstack(fill_value=0)
        .reindex(index=products, columns=dates.strftime("%Y-%m-%d"), fill_value=0)
        .to_numpy()
        for _, group in frame.groupby("channel")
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
    channel_sales = channels(sales_path, products, dates)
    candidates = {}
    for month in pd.period_range("2010-02", rows.month.max(), freq="M"):
        start = dates.get_loc(month.start_time)
        cut = start + 7
        end = start + month.days_in_month
        features, _, known, actual = build_month(sales, dates, start, 7)
        parts = []
        for channel in channel_sales:
            recent = [
                channel[:, max(0, cut - days) : cut].sum(axis=1)
                for days in (7, 28, 56, 84)
            ]
            channel_scale = np.maximum(5, recent[-1] / 3)
            enriched = np.column_stack(
                [
                    features,
                    np.log1p(channel_scale),
                    *(period / channel_scale for period in recent),
                ]
            )
            target = channel[:, cut:end].sum(axis=1) / channel_scale
            parts.append((enriched, channel_scale, target))
        current = rows.month.eq(str(month))
        if current.any():
            np.testing.assert_allclose(
                known + actual, rows.loc[current, "actual"], atol=1e-4
            )
            prediction = []
            params = {
                "objective": "reg:squarederror",
                "max_depth": 3,
                "eta": 0.05,
                "nthread": 3,
                "seed": 42,
            }
            for index, (future, weight, _) in enumerate(parts):
                x, train_weight, y = [
                    np.concatenate(group)
                    for group in zip(*(entry[index] for entry in history), strict=True)
                ]
                model = xgb.train(
                    params,
                    xgb.DMatrix(x, label=np.log1p(y), weight=train_weight, nthread=3),
                    110,
                )
                value = (
                    np.maximum(
                        0, np.expm1(model.predict(xgb.DMatrix(future, nthread=3)))
                    )
                    * weight
                )
                prediction.append(value)
            baseline = rows.loc[current, "forecast"].to_numpy() - known
            alternate = rows.loc[current, "d4_q0_alloc"].to_numpy() - known
            for fraction in (0.5, 1, 1.5):
                raw = prediction[1] + fraction * (prediction[0] + prediction[2])
                allocated = raw * baseline.sum() / raw.sum()
                for name, pred in (
                    ("raw", raw),
                    ("allocated", allocated),
                    ("blend", (allocated + alternate) / 2),
                ):
                    key = f"{name}_{fraction}"
                    candidates.setdefault(key, np.empty(len(rows)))[current] = (
                        known + pred
                    )
            print(month, flush=True)
        history.append(parts)
    selection = rows.month.le("2011-05")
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
                for mask in (selection, ~selection)
            ],
        )
    rows.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "source", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
