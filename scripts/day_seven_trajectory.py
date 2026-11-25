"""Test first-week ordering and weekly trajectory features at a fixed cutoff."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from invoice_frequency_value_revenue import invoice_counts
from product_month_start_revenue import build_month, load_sales


def trajectory(values, counts, start, dates):
    cutoff = start + 7
    recent = slice(max(0, start - 84), start)
    weekdays = dates.day_of_week.to_numpy()
    blocks = []
    for series in (values, counts):
        past = series[:, recent]
        total = past.sum(axis=1)
        typical = np.maximum(1, total / past.shape[1])
        week = series[:, start:cutoff]
        profile = np.column_stack(
            [past[:, weekdays[recent] == day].mean(axis=1) for day in range(7)]
        )
        reference = profile[:, weekdays[start:cutoff]]
        daily = np.log1p(week / typical[:, None]) - np.log1p(
            reference / typical[:, None]
        )
        weighted_change = recent_week_change(week, reference, typical)
        active = series[:, max(0, cutoff - 28) : cutoff] > 0
        last = np.where(active, np.arange(active.shape[1])[None, :], -1).max(axis=1)
        previous = [
            series[:, max(0, start - 7 * lag) : start - 7 * (lag - 1)].sum(axis=1)
            for lag in (1, 2, 3, 4)
        ]
        blocks.extend(
            [
                daily,
                weighted_change,
                (active.shape[1] - 1 - last),
                np.column_stack(previous) / typical[:, None] / 7,
            ]
        )
    return np.column_stack(blocks)


def recent_week_change(week, reference, typical):
    ratios = np.log1p(week / typical[:, None]) - np.log1p(reference / typical[:, None])
    return np.column_stack(
        (
            ratios[:, -3:].mean(axis=1) - ratios[:, :4].mean(axis=1),
            ratios.std(axis=1),
            (week > 0).sum(axis=1),
        )
    )


def evaluate(sales_path, source, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    counts = invoice_counts(sales_path, products, dates)
    history = []
    predictions = {}
    for month in pd.period_range("2010-02", rows.month.max(), freq="M"):
        start = dates.get_loc(month.start_time)
        common, scale, known, actual = build_month(sales, dates, start, 7)
        shape = trajectory(sales["revenue"], counts, start, dates)
        features = np.column_stack([common, shape])
        current = rows.month.eq(str(month))
        if current.any():
            old, weight, target = [
                np.concatenate(part) for part in zip(*history, strict=True)
            ]
            np.testing.assert_allclose(
                known + actual, rows.loc[current, "actual"], atol=1e-4
            )
            baseline = rows.loc[current, "forecast"].to_numpy() - known
            anchor = rows.loc[current, "d4_q0_alloc"].to_numpy() - known
            for depth in (3, 5):
                for include in (False, True):
                    width = features.shape[1] if include else common.shape[1]
                    params = {
                        "objective": "reg:squarederror",
                        "max_depth": depth,
                        "eta": 0.045,
                        "nthread": 3,
                        "seed": 42,
                        "min_child_weight": 300,
                    }
                    train = xgb.DMatrix(
                        old[:, :width], label=np.log1p(target), weight=weight, nthread=3
                    )
                    model = xgb.train(params, train, 130)
                    raw = (
                        np.maximum(
                            0,
                            np.expm1(
                                model.predict(
                                    xgb.DMatrix(features[:, :width], nthread=3)
                                )
                            ),
                        )
                        * scale
                    )
                    value = raw * baseline.sum() / raw.sum()
                    for method, predict in (
                        ("raw", raw),
                        ("allocated", value),
                        ("blend", (value + anchor) / 2),
                    ):
                        tag = f"d{depth}_trajectory{include}_{method}"
                        predictions.setdefault(tag, np.empty(len(rows)))[current] = (
                            known + predict
                        )
            print(month, flush=True)
        history.append((features, scale, actual / scale))
    selection = rows.month.le("2011-05")
    for tag, forecast in predictions.items():
        rows[tag] = forecast
        error = forecast - rows.actual
        print(
            tag,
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
