"""Reconcile monthly product forecasts using product-specific demand quantiles."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from month_start_calibration import KEYS, score
from month_start_pooled_mix import features, load_series
from month_start_product_mix import SELECTION_END

ALPHAS = np.array([0.1, 0.25, 0.5, 0.75, 0.9], dtype=np.float32)


def reconcile_quantiles(quantiles, budget):
    values = np.sort(np.maximum(0, quantiles), axis=1)
    totals = values.sum(axis=0)
    higher = int(np.searchsorted(totals, budget))
    if higher == 0 or higher == len(totals):
        edge = values[:, higher if higher == 0 else -1]
        return edge * (budget / edge.sum()) if edge.sum() else None
    lower = higher - 1
    fraction = (budget - totals[lower]) / (totals[higher] - totals[lower])
    return (1 - fraction) * values[:, lower] + fraction * values[:, higher]


def generate(rows, dates, arrays):
    issues = {dates.get_loc(pd.Timestamp(month + "-01")): month for month in rows.month.unique()}
    starts = sorted(set(range(112, max(issues), 7)) | set(issues))
    samples = []
    results = []
    for day in starts:
        horizon = dates[day].days_in_month if day in issues else 28
        inputs, scale = features(arrays, day, horizon)
        if day in issues:
            month = issues[day]
            group = rows.loc[rows.month.eq(month)].copy()
            history = [sample for sample in samples if sample[0] <= day]
            training = xgb.QuantileDMatrix(
                np.concatenate([sample[1] for sample in history]),
                label=np.concatenate([sample[2] for sample in history]),
                weight=np.concatenate([sample[3] for sample in history]),
                nthread=4,
            )
            live = xgb.QuantileDMatrix(inputs, ref=training, nthread=4)
            model = xgb.train(
                dict(
                    objective="reg:quantileerror",
                    quantile_alpha=ALPHAS,
                    max_depth=4,
                    eta=0.06,
                    nthread=4,
                    seed=42,
                    tree_method="hist",
                ),
                training,
                num_boost_round=100,
            )
            quantiles = np.maximum(0, model.predict(live)) * scale[:, None] * 10_000
            budget = group.candidate_units.sum()
            median = quantiles[:, 2]
            group["median"] = (
                median * budget / median.sum() if median.sum() else group.candidate_units
            )
            common = reconcile_quantiles(quantiles, budget)
            group["interpolated"] = common if common is not None else group.candidate_units
            results.append(group)
            print(f"Forecasted {month}", flush=True)
        target = arrays[0][:, day + horizon] - arrays[0][:, day]
        samples.append((day + horizon, inputs, target / scale, scale))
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
    base_error = (early.candidate_units - early.actual_units).abs()
    best = rows.candidate_units.copy()
    chosen = None
    best_gain = 0
    for method in ("median", "interpolated"):
        for weight in (0.25, 0.5, 1):
            forecast = (1 - weight) * rows.candidate_units + weight * rows[method]
            gain = base_error - (forecast.loc[selection] - early.actual_units).abs()
            by_month = gain.groupby(early.month).sum()
            robust = gain.sum() > max(0, by_month.max())
            wape, _ = score(early.actual_units, forecast.loc[selection])
            print(f"selection {method} {weight}: WAPE {wape:.4f}, robust {robust}")
            if robust and gain.sum() > best_gain:
                chosen, best_gain, best = (method, weight), gain.sum(), forecast
    print(f"Selected on earlier months: {chosen}")
    control = rows.loc[~selection]
    for name, prediction in (
        ("reference", control.candidate_units),
        ("selected", best.loc[~selection]),
    ):
        wape, bias = score(control.actual_units, prediction)
        print(f"historical {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    rows["quantile_units"] = best
    rows[[*KEYS, "actual_units", "candidate_units", "quantile_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
