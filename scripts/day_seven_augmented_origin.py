"""Train on nearby historical issue dates while evaluating exactly at day seven."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from product_month_start_revenue import build_month, load_sales


def sample(sales, dates, start, days):
    features, scale, observed, remaining = build_month(sales, dates, start, days)
    month = dates[start]
    end = start + month.days_in_month
    future_days = dates[start + days : end].day_of_week
    weekdays = [(future_days == day).sum() for day in range(7)]
    calendar = np.tile(
        [days, month.days_in_month - days, month.day_of_week, *weekdays],
        (len(scale), 1),
    )
    return np.column_stack([features, calendar]), scale, observed, remaining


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
        samples = {day: sample(sales, dates, start, day) for day in (4, 7, 10)}
        features, scale, observed, remaining = samples[7]
        current = rows.month.eq(str(month))
        if current.any():
            np.testing.assert_allclose(
                observed + remaining, rows.loc[current, "actual"], atol=1e-4
            )
            base = rows.loc[current, "forecast"].to_numpy() - observed
            anchor = rows.loc[current, "d4_q0_alloc"].to_numpy() - observed
            for days in ((7,), (4, 7, 10)):
                train = [period[day] for period in history for day in days]
                x, weight, _, target = [
                    np.concatenate(values) for values in zip(*train, strict=True)
                ]
                fit = xgb.DMatrix(
                    x, label=np.log1p(target / weight), weight=weight, nthread=3
                )
                for depth in (3, 5):
                    params = {
                        "objective": "reg:squarederror",
                        "max_depth": depth,
                        "eta": 0.05,
                        "min_child_weight": 400,
                        "seed": 42,
                        "nthread": 3,
                    }
                    model = xgb.train(params, fit, 120)
                    forecast = model.predict(xgb.DMatrix(features, nthread=3))
                    value = np.maximum(0, np.expm1(forecast)) * scale
                    allocated = value * base.sum() / value.sum()
                    for name, pred in (
                        ("raw", value),
                        ("allocated", allocated),
                        ("blend", (allocated + anchor) / 2),
                    ):
                        label = f"calendar{len(days)}_depth{depth}_{name}"
                        predictions.setdefault(label, np.empty(len(rows)))[current] = (
                            observed + pred
                        )
            print(month, flush=True)
        history.append(samples)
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
