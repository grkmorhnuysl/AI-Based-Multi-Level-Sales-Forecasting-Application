"""Measure the contribution of product identity to fixed-price quantity forecasts."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from catboost import CatBoostRegressor
from month_start_calibration import KEYS, score
from month_start_order_components import prepare
from month_start_pooled_mix import load_series
from month_start_product_mix import SELECTION_END


def identify(matrix, products):
    data = pd.DataFrame(matrix)
    data.columns = data.columns.astype(str)
    data["product"] = products
    data["family"] = pd.Series(products).str.replace(r"(?<=\d)[A-Za-z]+$", "", regex=True)
    return data


def generate(rows, dates, arrays, products):
    issues = {dates.get_loc(pd.Timestamp(month + "-01")): month for month in rows.month.unique()}
    origins = sorted(set(range(112, max(issues), 7)) | set(issues))
    samples = []
    projected = []
    for day in origins:
        date = dates[day]
        horizon = date.days_in_month if day in issues else 28
        inputs, labels, weights, scales, price = prepare(arrays, day, horizon)
        angle = 2 * np.pi * (date.day_of_year - 1) / 365.25
        calendar = np.tile([np.sin(angle), np.cos(angle), date.day_of_week], (len(products), 1))
        inputs = np.column_stack([inputs, calendar]).astype(np.float32)
        if day in issues:
            month = issues[day]
            group = rows.loc[rows.month.eq(month)].copy()
            history = [sample[1:] for sample in samples if sample[0] <= day]
            train_x, train_y, train_w = (
                np.concatenate(values) for values in zip(*history, strict=True)
            )
            paired = (
                ("base", train_x, inputs, []),
                (
                    "identity",
                    identify(train_x, np.tile(products, len(history))),
                    identify(inputs, products),
                    ["product", "family"],
                ),
            )
            for name, training, current, cat_features in paired:
                model = CatBoostRegressor(
                    loss_function="Huber:delta=0.45",
                    depth=4,
                    iterations=140,
                    learning_rate=0.07,
                    thread_count=6,
                    random_seed=42,
                    allow_writing_files=False,
                    verbose=False,
                    cat_features=cat_features,
                )
                model.fit(training, train_y, sample_weight=train_w)
                forecast = np.maximum(0, model.predict(current)) * scales[0] * price
                if forecast.sum() <= 0:
                    raise ValueError("Expected positive total revenue")
                group[name] = forecast * group.returns_units.sum() / forecast.sum()
            projected.append(group)
            print(f"Forecasted {month}", flush=True)
        samples.append((day + horizon, inputs, labels[:, 0], weights[:, 0]))
    return pd.concat(projected, ignore_index=True)


def adjust(rows, scope, weight):
    anchor = rows.returns_units
    rank = anchor.groupby(rows.month).rank(method="first", ascending=False)
    delta = rows.identity - rows.base
    if scope == 481:
        delta = delta.where(rank.le(481), 0)
    value = (anchor + weight * delta).clip(lower=0)
    budget = anchor.groupby(rows.month).transform("sum")
    total = value.groupby(rows.month).transform("sum")
    return (value * budget / total.replace(0, np.nan)).fillna(anchor)


def evaluate(source, sales, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    products = rows["product"].unique()
    if (
        rows.empty
        or rows.duplicated(KEYS).any()
        or not rows.groupby("month").size().eq(len(products)).all()
    ):
        raise ValueError("Expected the same product cohort every month")
    dates, arrays = load_series(sales, products, enriched=False)
    rows = generate(rows, dates, arrays, products)
    selection = rows.month.le(SELECTION_END)
    early = rows.loc[selection]
    reference = (early.returns_units - early.actual_units).abs()
    chosen = None
    best_gain = 0
    best = rows.returns_units.copy()
    for scope in (481, len(products)):
        for weight in (0.25, 0.5):
            prediction = adjust(rows, scope, weight)
            gain = reference - (prediction.loc[selection] - early.actual_units).abs()
            robust = gain.sum() > max(0, gain.groupby(early.month).sum().max())
            wape, _ = score(early.actual_units, prediction.loc[selection])
            print(f"selection {scope}/{weight}: WAPE {wape:.4f}, robust {robust}")
            if robust and gain.sum() > best_gain:
                chosen, best_gain, best = (scope, weight), gain.sum(), prediction
    print(f"Selected on earlier months: {chosen}")
    control = rows.loc[~selection]
    for name, prediction in (
        ("reference", control.returns_units),
        ("selected", best.loc[~selection]),
    ):
        wape, bias = score(control.actual_units, prediction)
        print(f"historical {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    rows["identity_units"] = best
    rows[[*KEYS, "actual_units", "returns_units", "identity_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
