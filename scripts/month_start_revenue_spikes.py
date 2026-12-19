"""Test recent burst timing in a separate month-start spike probability model."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from month_start_calibration import KEYS, score
from month_start_pooled_mix import features, load_series
from month_start_product_mix import SELECTION_END


def inputs(arrays, day, horizon):
    base, scale = features(arrays, day, horizon)
    finance = arrays[0]
    weekly = np.diff(finance[:, day - 168 : day + 1 : 7], axis=1)
    older, recent = weekly[:, :12], weekly[:, 12:]
    usual = np.maximum(5, np.quantile(older, 0.75, axis=1))
    burst = recent > 2.5 * usual[:, None]
    any_burst = burst.any(axis=1)
    age = np.where(any_burst, burst[:, ::-1].argmax(axis=1), recent.shape[1])
    recent_total = recent.sum(axis=1)
    peak = np.maximum(1, recent.max(axis=1))
    tail = np.column_stack(
        [
            age,
            burst.sum(axis=1),
            np.log1p(peak / usual),
            peak / np.maximum(1, recent_total),
            np.log1p((older > 2.5 * usual[:, None]).sum(axis=1)),
            np.log1p(np.quantile(older, 0.95, axis=1)),
            np.log1p(np.quantile(recent, 0.95, axis=1)),
        ]
    ).astype(np.float32)
    return base, tail, scale


def fit(history, current, extra):
    fields = [
        np.column_stack((item[0], item[1])) if extra else item[0] for item in history
    ]
    x = np.concatenate(fields)
    y = np.concatenate([item[2] for item in history])
    weights = np.concatenate([item[3] for item in history])
    training = xgb.DMatrix(x, label=y, weight=weights, nthread=3)
    base, tail, _ = current
    live = xgb.DMatrix(np.column_stack([base, tail]) if extra else base, nthread=3)
    model = xgb.train(
        {
            "objective": "binary:logistic",
            "max_depth": 3,
            "eta": 0.08,
            "min_child_weight": 10,
            "nthread": 3,
            "seed": 42,
            "tree_method": "hist",
        },
        training,
        num_boost_round=55,
    )
    return model.predict(live).astype(np.float64)


def generate(rows, dates, arrays):
    issues = {
        dates.get_loc(pd.Timestamp(month)): month for month in rows.month.unique()
    }
    starts = sorted(set(range(168, max(issues), 14)) | set(issues))
    samples = []
    results = []
    for day in starts:
        horizon = dates[day].days_in_month if day in issues else 28
        current = inputs(arrays, day, horizon)
        base, tail, scale = current
        if day in issues:
            month = issues[day]
            group = rows.loc[rows.month.eq(month)].copy()
            truncated = inputs([array[:, : day + 1] for array in arrays], day, horizon)
            for full, prefix in zip(current, truncated, strict=True):
                np.testing.assert_array_equal(full, prefix)
            history = [sample[1:] for sample in samples if sample[0] <= day]
            original = fit(history, current, extra=False)
            enhanced = fit(history, current, extra=True)
            group["direct_prob"] = original
            group["burst_prob"] = enhanced
            group["increment"] = (enhanced - original) * scale * 10_000
            results.append(group)
            print(f"Forecasted {month}", flush=True)
        amount = arrays[0][:, day + horizon] - arrays[0][:, day]
        cutoff = np.maximum(250, 1.5 * scale * horizon / 28)
        label = amount >= cutoff
        if day in issues:
            np.testing.assert_allclose(
                amount * 10_000, group.actual_units, atol=0.01, rtol=0
            )
            group["spike"] = label
        samples.append((day + horizon, base, tail, label, np.sqrt(scale)))
    return pd.concat(results, ignore_index=True)


def evaluate(source, sales, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        KEYS, ignore_index=True
    )
    if rows.empty or rows.duplicated(KEYS).any():
        raise ValueError("Expected unique product-month rows")
    products = rows["product"].unique()
    for _, group in rows.groupby("month"):
        np.testing.assert_array_equal(group["product"], products)
    dates, arrays = load_series(sales, products, enriched=False)
    rows = generate(rows, dates, arrays)
    base = rows.hurdle_units
    budget = base.groupby(rows.month).transform("sum")
    selection = rows.month.le(SELECTION_END)
    early = rows.loc[selection]
    reference = (early.actual_units - early.hurdle_units).abs()
    rank = base.groupby(rows.month).rank(method="first", ascending=False)
    best_gain, chosen, winner = 0, "reference", base
    for limit in (481, len(products)):
        increment = rows.increment.where(rank.le(limit), 0)
        for gain in (0.5, 1.0, 1.5):
            revised = (base + gain * increment).clip(lower=0)
            forecast = revised * budget / revised.groupby(rows.month).transform("sum")
            saved = reference - (early.actual_units - forecast.loc[selection]).abs()
            stable = saved.sum() > max(0, saved.groupby(early.month).sum().max())
            wape, bias = score(early.actual_units, forecast.loc[selection])
            print(
                f"selection {limit}/{gain}: WAPE {wape:.4f}, bias {bias:+.4f}, stable={stable}"
            )
            if stable and saved.sum() > best_gain:
                best_gain, chosen, winner = saved.sum(), (limit, gain), forecast
    for period, panel in (("selection", early), ("historical", rows.loc[~selection])):
        ref, _ = score(panel.actual_units, panel.hurdle_units)
        wape, bias = score(panel.actual_units, winner.loc[panel.index])
        losses = (panel.actual_units - panel.hurdle_units).abs()
        share = losses.where(panel.spike, 0).sum() / losses.sum()
        target = panel.spike.astype(float)
        before = (target - panel.direct_prob).pow(2).mean()
        after = (target - panel.burst_prob).pow(2).mean()
        print(
            f"{period} {chosen}: WAPE {ref:.4f} -> {wape:.4f}, bias {bias:+.4f}, "
            f"spikes {int(target.sum())}, spike error share {share:.2%}, Brier {before:.5f} -> {after:.5f}"
        )
    np.testing.assert_allclose(
        winner.groupby(rows.month).sum(), base.groupby(rows.month).sum()
    )
    rows["candidate_units"] = winner
    rows[
        [
            *KEYS,
            "actual_units",
            "hurdle_units",
            "candidate_units",
            "spike",
            "direct_prob",
            "burst_prob",
        ]
    ].to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
