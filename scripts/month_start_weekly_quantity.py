"""Compare weekly and monthly quantity targets at the same month-start cutoff."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from month_start_calibration import KEYS, score
from month_start_order_components import prepare
from month_start_pooled_mix import load_series
from month_start_product_mix import SELECTION_END


def calendar_fields(inputs, date, offset, length):
    target = date + pd.Timedelta(days=offset)
    angle = 2 * np.pi * target.day_of_year / 365.25
    fields = np.tile(
        [offset / 28, length / 7, np.sin(angle), np.cos(angle), target.day_of_week],
        (len(inputs), 1),
    )
    return np.column_stack([inputs, fields]).astype(np.float32)


def weekly_blocks(horizon):
    return [(offset, min(7, horizon - offset)) for offset in range(0, horizon, 7)]


def generate(rows, dates, arrays):
    issues = {dates.get_loc(pd.Timestamp(month + "-01")): month for month in rows.month.unique()}
    origins = sorted(set(range(112, max(issues), 14)) | set(issues))
    samples = {"monthly": [], "weekly": []}
    results = []
    for day in origins:
        date = dates[day]
        horizon = date.days_in_month if day in issues else 28
        inputs, _, weights, scales, price = prepare(arrays, day, horizon)
        unit_scale = scales[0]
        blocks = {"monthly": [(0, horizon)], "weekly": weekly_blocks(horizon)}
        if day in issues:
            month = issues[day]
            group = rows.loc[rows.month.eq(month)].copy()
            for name, plan in blocks.items():
                history = [item[1:] for item in samples[name] if item[0] <= day]
                x, y, weight = (np.concatenate(values) for values in zip(*history, strict=True))
                fit = xgb.DMatrix(x, label=y, weight=weight, nthread=4)
                model = xgb.train(
                    dict(
                        objective="reg:squarederror",
                        max_depth=4,
                        max_bin=128,
                        eta=0.06,
                        nthread=4,
                        seed=42,
                        tree_method="hist",
                    ),
                    fit,
                    num_boost_round=95,
                )
                quantity = np.zeros(len(inputs))
                for offset, length in plan:
                    live = xgb.DMatrix(calendar_fields(inputs, date, offset, length), nthread=4)
                    quantity += np.maximum(0, model.predict(live)) * unit_scale * length / 28
                forecast = quantity * price
                if forecast.sum() <= 0:
                    raise ValueError("Expected positive portfolio revenue")
                group[name] = forecast * (group.returns_units.sum() / forecast.sum())
            results.append(group)
            print(f"Forecasted {month}", flush=True)
        # Even early weeks from an origin wait until the full target window has closed.
        for name, plan in blocks.items():
            for offset, length in plan:
                start = day + offset
                amount = arrays[1][:, start + length] - arrays[1][:, start]
                target = (amount / unit_scale * 28 / length).clip(0, 6)
                samples[name].append(
                    (
                        day + horizon,
                        calendar_fields(inputs, date, offset, length),
                        target,
                        weights[:, 0] * length / 28,
                    )
                )
    return pd.concat(results, ignore_index=True)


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
    rows = generate(rows, dates, arrays)
    selection = rows.month.le(SELECTION_END)
    early = rows.loc[selection]
    base = rows.returns_units
    rank = base.groupby(rows.month).rank(method="first", ascending=False)
    budget = base.groupby(rows.month).transform("sum")
    reference_error = (early.returns_units - early.actual_units).abs()
    chosen, best_gain, winner = None, 0, base.copy()
    for scope in ("all", "top481"):
        difference = rows.weekly - rows.monthly
        if scope == "top481":
            difference = difference.where(rank.le(481), 0)
        for weight in (0.25, 0.5):
            adjusted = (base + difference * weight).clip(lower=0)
            forecast = adjusted * budget / adjusted.groupby(rows.month).transform("sum")
            gain = reference_error - (forecast.loc[selection] - early.actual_units).abs()
            robust = gain.sum() > max(0, gain.groupby(early.month).sum().max())
            wape, _ = score(early.actual_units, forecast.loc[selection])
            print(f"selection {scope}/{weight}: WAPE {wape:.4f}, robust {robust}")
            if robust and gain.sum() > best_gain:
                chosen, best_gain, winner = (scope, weight), gain.sum(), forecast
    print(f"Selected on earlier months: {chosen}")
    test = rows.loc[~selection]
    for name, forecast in (("reference", test.returns_units), ("selected", winner.loc[~selection])):
        wape, bias = score(test.actual_units, forecast)
        print(f"historical {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    rows["weekly_units"] = winner
    rows[[*KEYS, "actual_units", "returns_units", "weekly_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
