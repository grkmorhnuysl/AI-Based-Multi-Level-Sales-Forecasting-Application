"""Transfer lessons from earlier product-share errors across similar forecast rows."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from month_start_calibration import KEYS, score
from month_start_pooled_mix import features, load_series
from month_start_product_mix import SELECTION_END

PRIOR_DAYPARTS = [f"daypart_{index}" for index in range(4, 12)]


def generate(rows, dates, arrays, use_teacher=False, use_dayparts=False):
    history = []
    results = []
    for month, group in rows.groupby("month", sort=True):
        group = group.copy()
        issue = pd.Timestamp(month)
        day = dates.get_loc(issue)
        daily, _ = features(arrays, day, issue.days_in_month)
        anchor = group.returns_units.to_numpy()
        scale = np.maximum(anchor, 100 * 10_000)
        estimates = group[["absolute", "squared", "log"]].to_numpy(copy=True)
        estimates *= anchor.sum() / estimates.sum(axis=0).clip(min=1)
        recent = (
            np.mean([item[1] for item in history[-3:]], axis=0) if history else np.zeros(len(group))
        )
        fields = np.column_stack(
            [
                daily,
                np.log1p(anchor / 10_000),
                group.high_volume,
                (estimates - anchor[:, None]) / scale[:, None],
                (group.candidate_units.to_numpy() - anchor) / scale,
                recent,
            ]
        )
        group["abs_delta"] = 0.0
        second = "teacher" if use_teacher else "dayparts" if use_dayparts else "squared"
        group[f"{second}_delta"] = 0.0
        extended = (
            np.column_stack([fields, group[PRIOR_DAYPARTS].to_numpy()]) if use_dayparts else fields
        )
        if len(history) >= 3:
            train_x, train_y, weights, soft, expanded = (
                np.concatenate(values) for values in zip(*history, strict=True)
            )
            if use_dayparts:
                alternate = ("dayparts", "reg:absoluteerror", train_y)
            elif use_teacher:
                alternate = ("teacher", "reg:absoluteerror", soft)
            else:
                alternate = ("squared", "reg:squarederror", train_y)
            for name, objective, target in (("abs", "reg:absoluteerror", train_y), alternate):
                training, testing = (
                    (expanded, extended) if name == "dayparts" else (train_x, fields)
                )
                train = xgb.DMatrix(training, label=target, weight=weights, nthread=3)
                live = xgb.DMatrix(testing, nthread=3)
                model = xgb.train(
                    dict(
                        objective=objective,
                        max_depth=2,
                        eta=0.08,
                        nthread=3,
                        seed=42,
                        tree_method="hist",
                    ),
                    train,
                    num_boost_round=60,
                )
                group[f"{name}_delta"] = model.predict(live).clip(-0.5, 0.5) * scale
        if use_teacher or use_dayparts:
            group[f"{second}_delta"] -= group.abs_delta
        results.append(group)
        actual = group.actual_units.to_numpy()
        normalized_error = (actual * (anchor.sum() / actual.sum()) - anchor) / scale
        bounded = normalized_error.clip(-1, 1)
        soft = bounded
        if use_teacher:
            forecast = group.teacher_gbp.to_numpy()
            teacher_error = (forecast * (anchor.sum() / forecast.sum()) - anchor) / scale
            soft = ((normalized_error + teacher_error) / 2).clip(-1, 1)
        history.append((fields, bounded, scale / 10_000, soft, extended))
    return pd.concat(results, ignore_index=True)


def blend(rows, method, scope, weight):
    current = rows.returns_units
    rank = current.groupby(rows.month).rank(method="first", ascending=False)
    relevant = rows if scope == "all" else rows.loc[rank.le(scope)]
    anchor = relevant.returns_units
    updated = (anchor + weight * relevant[f"{method}_delta"]).clip(lower=0)
    total = updated.groupby(relevant.month).transform("sum")
    budget = anchor.groupby(relevant.month).transform("sum")
    forecast = current.copy()
    forecast.loc[relevant.index] = (updated * budget / total.replace(0, np.nan)).fillna(anchor)
    return forecast


def evaluate(source, pooled, sales, output, teacher=None, dayparts=None):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    columns = [*KEYS, "high_volume", "absolute", "squared", "log"]
    extra = pd.read_csv(pooled, usecols=columns, dtype={"product": str})
    rows = rows.merge(extra, on=KEYS, how="left", validate="one_to_one")
    if dayparts:
        rows["returns_units"] = rows.hurdle_units
        rows["candidate_units"] = rows.chronos_units
        parts = pd.read_csv(
            dayparts, usecols=[*KEYS, "actual", *PRIOR_DAYPARTS], dtype={"product": str}
        )
        rows = rows.merge(parts, on=KEYS, how="left", validate="one_to_one")
        if not np.isfinite(rows[PRIOR_DAYPARTS]).all().all():
            raise ValueError("Expected matched month-start invoice time features")
        np.testing.assert_allclose(rows.actual * 10_000, rows.actual_units, atol=0.01, rtol=0)
    if teacher:
        teacher_rows = pd.read_csv(
            teacher, usecols=[*KEYS, "actual", "observed_days", "d4_q0"], dtype={"product": str}
        ).rename(columns={"d4_q0": "teacher_gbp"})
        rows = rows.merge(teacher_rows, on=KEYS, how="left", validate="one_to_one")
        if not rows.observed_days.eq(7).all() or not np.isfinite(rows.teacher_gbp).all():
            raise ValueError(
                "Expected valid seventh-day teaching forecasts for every product-month"
            )
        np.testing.assert_allclose(rows.actual * 10_000, rows.actual_units, atol=0.01, rtol=0)
    products = rows["product"].unique()
    if (
        rows.empty
        or rows[columns].isna().any().any()
        or not rows.groupby("month").size().eq(len(products)).all()
    ):
        raise ValueError("Expected matched forecasts for the same cohort every month")
    dates, arrays = load_series(sales, products, enriched=False)
    rows = generate(
        rows, dates, arrays, use_teacher=teacher is not None, use_dayparts=dayparts is not None
    )
    selection = rows.month.le(SELECTION_END)
    early = rows.loc[selection]
    reference = (early.returns_units - early.actual_units).abs()
    winner = rows.returns_units.copy()
    chosen = None
    best_gain = 0
    methods = ("dayparts",) if dayparts else ("teacher",) if teacher else ("abs", "squared")
    for method in methods:
        for scope in ("all", 481 if teacher or dayparts else 100):
            for weight in (0.25, 0.5):
                forecast = blend(rows, method, scope, weight)
                gain = reference - (forecast.loc[selection] - early.actual_units).abs()
                robust = gain.sum() > max(0, gain.groupby(early.month).sum().max())
                wape, _ = score(early.actual_units, forecast.loc[selection])
                print(f"selection {method}/{scope}/{weight}: WAPE {wape:.4f}, robust {robust}")
                if robust and gain.sum() > best_gain:
                    chosen, best_gain, winner = (method, scope, weight), gain.sum(), forecast
    print(f"Selected on earlier months: {chosen}")
    control = rows.loc[~selection]
    for name, forecast in (
        ("reference", control.returns_units),
        ("selected", winner.loc[~selection]),
    ):
        wape, bias = score(control.actual_units, forecast)
        print(f"historical {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    rows["residual_units"] = winner
    rows[[*KEYS, "actual_units", "returns_units", "residual_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "pooled", "sales", "output"):
        parser.add_argument(field, type=Path)
    signals = parser.add_mutually_exclusive_group()
    signals.add_argument("--teacher", type=Path)
    signals.add_argument("--dayparts", type=Path)
    evaluate(**vars(parser.parse_args()))
