"""Compare pooled dynamic demand factors with product-local weekly estimates."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_model_suite import allocate
from product_month_start_revenue import load_sales
from verify_day_seven_target import CONTROL_MONTHS, KEYS, read_panel

SPECS = [("local", 0, 0.0)] + [
    (mode, factors, gain)
    for mode in ("damped", "autoregression")
    for factors in (3, 8)
    for gain in (0.25, 0.5, 1.0)
]


def factor_path(scores, length, mode):
    if mode == "damped":
        persistence = 0.65 ** np.arange(1, length + 1)
        return persistence[:, None] * scores[-1]
    examples = np.column_stack((scores[2:-1], scores[1:-2], scores[:-3]))
    penalty = 0.4 * np.square(examples).sum() / examples.shape[1]
    coefficients = np.linalg.solve(
        examples.T @ examples + penalty * np.eye(examples.shape[1]), examples.T @ scores[3:]
    )
    lag = scores[-3:].copy()
    forecasts = []
    bound = 2 * np.std(scores, axis=0)
    for _ in range(length):
        forecast = np.clip(lag[::-1].ravel() @ coefficients, -bound, bound)
        forecasts.append(forecast)
        lag = np.vstack((lag[1:], forecast))
    return np.asarray(forecasts)


def estimates(cash, cutoff, horizon):
    weeks = min(52, cutoff // 7)
    weekly = cash[:, cutoff - weeks * 7 : cutoff].reshape(len(cash), weeks, 7).sum(axis=2).T
    scale = 5 + (weekly[-20:].mean(axis=0))
    value = np.sqrt(weekly / scale)
    center = value.mean(axis=0)
    shifted = value - center
    importance = np.power(scale / np.median(scale), 0.25).clip(0.4, 4)
    u, s, v = np.linalg.svd(shifted * importance, full_matrices=False)
    recent = value[-5:].mean(axis=0)
    lengths = np.minimum(7, horizon - np.arange((horizon + 6) // 7) * 7)
    local = np.maximum(0, recent) ** 2 * scale * horizon / 7
    changes = {}
    for count in (3, 8):
        scores = u[:, :count] * s[:count]
        loadings = v[:count] / importance
        factor_recent = scores[-5:].mean(axis=0) @ loadings
        for mode in ("damped", "autoregression"):
            future = factor_path(scores, len(lengths), mode) @ loadings
            prediction = np.maximum(0, recent - factor_recent + future) ** 2
            changes[mode, count] = (prediction.T @ lengths) * scale / 7 - local
    return changes


def run(sales_path, anchor_path, huber_archive, output):
    rows = pd.read_csv(
        anchor_path, dtype={"product": str}, usecols=[*KEYS, "observed", "actual", "anchor"]
    )
    control = read_panel(anchor_path, "anchor")
    prior = pd.read_csv(
        huber_archive, dtype={"product": str}, usecols=[*KEYS, "adapter_False_g0.5"]
    )
    first_control = CONTROL_MONTHS[0]
    panel = rows.merge(prior, on=KEYS, how="left", validate="one_to_one").sort_values(KEYS)
    earlier = panel.month.lt(first_control)
    panel.loc[earlier, "anchor"] = panel.loc[earlier, "adapter_False_g0.5"]
    products = control["product"].unique()
    dates = pd.date_range("2009-12-01", pd.Period(control.month.max()).end_time.normalize())
    cash = load_sales(sales_path, products, dates)["revenue"]
    errors = dict.fromkeys(SPECS, 0.0)
    for month, group in panel.groupby("month"):
        if month == first_control:
            locked = min(SPECS, key=errors.__getitem__)
            print("Selected:", locked, errors, flush=True)
            errors = dict.fromkeys(SPECS, 0.0)
        period = pd.Period(month)
        start = dates.get_loc(period.start_time)
        np.testing.assert_array_equal(group["product"], products)
        np.testing.assert_allclose(
            cash[:, start : start + 7].sum(axis=1), group.observed, atol=1e-4
        )
        np.testing.assert_allclose(
            cash[:, start : start + period.days_in_month].sum(axis=1), group.actual, atol=1e-4
        )
        signals = estimates(cash, start + 7, period.days_in_month - 7)
        anchor = (group.anchor - group.observed).to_numpy()
        for mode, factors, gain in SPECS:
            if gain:
                adjustment = np.clip(signals[mode, factors], -0.35 * anchor, 0.35 * anchor)
                forecast = group.observed + allocate(anchor + gain * adjustment, anchor)
            else:
                forecast = group.anchor
            errors[mode, factors, gain] += (forecast - group.actual).abs().sum()
            panel.loc[group.index, f"{mode}_{factors}_{gain}"] = forecast
            if month >= first_control and (mode, factors, gain) == locked:
                panel.loc[group.index, "forecast"] = forecast
    total = panel.loc[~earlier, "actual"].sum()
    print("Historical WAPE:", {option: 100 * value / total for option, value in errors.items()})
    panel.drop(columns="adapter_False_g0.5").to_csv(output, mode="x", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("sales_path", "anchor_path", "huber_archive", "output"):
        parser.add_argument(field, type=Path)
    run(**vars(parser.parse_args()))
