"""Backtest direct subperiod forecasts for the remainder after the first seven days."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from product_month_start_revenue import build_month, load_sales


def build_blocks(sales, dates, month):
    issue = dates.get_loc(month.start_time)
    features, scale, observed, remainder = build_month(sales, dates, issue, 7)
    cutoff = issue + 7
    end = issue + month.days_in_month
    daily = sales["revenue"]
    blocks = []
    for start in range(cutoff, end, 7):
        stop = min(start + 7, end)
        week = (start - issue) // 7
        recent = daily[:, start - 28 : stop - 28].sum(axis=1) / scale
        annual = (
            daily[:, start - 364 : stop - 364].sum(axis=1) / scale
            if start >= 364
            else np.full(len(scale), np.nan)
        )
        day_of_week = dates[start].day_of_week
        block_features = np.column_stack(
            [
                features,
                recent,
                annual,
                np.full(len(scale), week),
                np.full(len(scale), stop - start),
                np.full(len(scale), day_of_week),
            ]
        )
        target = daily[:, start:stop].sum(axis=1)
        blocks.append((block_features, scale, target))
    return blocks, observed, remainder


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
        blocks, observed, actual = build_blocks(sales, dates, month)
        current = rows.month == str(month)
        if current.any():
            x, scale, target = (
                np.concatenate(parts) for parts in zip(*history, strict=True)
            )
            future_x, future_scale, _ = (
                np.concatenate(parts) for parts in zip(*blocks, strict=True)
            )
            np.testing.assert_allclose(
                observed + actual, rows.loc[current, "actual"], atol=1e-4
            )
            base = rows.loc[current, "forecast"].to_numpy() - observed
            xgb_month = rows.loc[current, "d4_q0_alloc"].to_numpy() - observed
            for objective, quantile in (
                ("reg:squarederror", 0),
                ("reg:quantileerror", 0.65),
                ("reg:tweedie", 0),
            ):
                response = target / scale
                params = {
                    "objective": objective,
                    "max_depth": 4,
                    "eta": 0.06,
                    "seed": 42,
                    "nthread": 4,
                }
                if objective == "reg:squarederror":
                    response = np.log1p(response)
                elif quantile:
                    params["quantile_alpha"] = quantile
                else:
                    params["tweedie_variance_power"] = 1.5
                model = xgb.train(
                    params, xgb.DMatrix(x, label=response, weight=scale, nthread=4), 100
                )
                result = model.predict(xgb.DMatrix(future_x, nthread=4))
                if objective == "reg:squarederror":
                    result = np.expm1(result)
                value = (
                    (np.maximum(0, result) * future_scale)
                    .reshape(len(blocks), len(products))
                    .sum(axis=0)
                )
                for kind, remaining in (
                    ("raw", value),
                    ("ref", value * base.sum() / value.sum()),
                    ("blend", (value * base.sum() / value.sum() + xgb_month) / 2),
                ):
                    name = objective[4:] + "_" + kind
                    predictions.setdefault(name, np.empty(len(rows)))[current] = (
                        observed + remaining
                    )
            print(month, flush=True)
        history.extend(blocks)
    selection = rows.month <= "2011-05"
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
