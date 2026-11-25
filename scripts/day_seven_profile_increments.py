"""Fit per-profile weights for matched forecast differences on closed months."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_forecast_increment import COLUMNS, KEYS, apply_delta
from product_month_start_revenue import load_sales
from scipy.optimize import minimize

SOURCES = ("weekly", "trajectory", "reorder", "budget")


def load_panel(directory):
    panel = None
    for name in SOURCES:
        source = pd.read_csv(
            directory / f"day-seven-local-{name}-adapter.csv", dtype={"product": str}
        )
        source[name] = source[COLUMNS[0]] - source[COLUMNS[1]]
        if panel is None:
            panel = source[KEYS + ["observed", "actual", "d4_q0_alloc", name]]
        else:
            panel = panel.merge(source[KEYS + [name]], on=KEYS, validate="one_to_one")
    return panel.dropna(subset=list(SOURCES)).sort_values(KEYS, ignore_index=True)


def profile_features(panel, sales_path):
    products = panel["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(panel.month.max()).end_time.normalize()
    )
    cash = load_sales(sales_path, products, dates)["revenue"]
    profiles = np.empty(len(panel), dtype=int)
    for month, group in panel.groupby("month"):
        start = dates.get_loc(pd.Timestamp(month + "-01"))
        first = cash[:, start : start + 7].sum(axis=1)
        np.testing.assert_allclose(first, group.observed, atol=1e-4)
        history = cash[:, start - 84 : start]
        activity = np.digitize((history > 0).sum(axis=1), [3, 14])
        growing = first > history.sum(axis=1) / 12
        profiles[group.index] = 2 * activity + growing
    return profiles


def estimate(panel, features, groups, target_group):
    anchor = panel.d4_q0_alloc.to_numpy()
    actual = panel.actual.to_numpy()
    center = np.tile([0.5, 0.5, 0, 0], (target_group, 1))
    scale = np.abs(features).mean(axis=0).clip(min=1)

    def loss(flat):
        weights = flat.reshape(center.shape)
        delta = (features * weights[groups]).sum(axis=1)
        residual = apply_delta(panel, anchor, delta, 1) - actual
        penalty = ((weights - center) ** 2 * scale).mean()
        return np.hypot(residual, 2).mean() + 0.12 * penalty

    result = minimize(
        loss, center.ravel(), method="L-BFGS-B", bounds=[(0, 3)] * center.size
    )
    if not result.success:
        raise RuntimeError(result.message)
    return result.x.reshape(center.shape)


def evaluate(directory, sales_path, incumbent, output):
    panel = load_panel(directory)
    profile = profile_features(panel, sales_path)
    variants = {"shared": (np.zeros(len(panel), dtype=int), 1), "profile": (profile, 6)}
    inputs = panel[list(SOURCES)].to_numpy()
    train = panel.month.lt("2011-05")
    validation = panel.month.eq("2011-05")
    before_control = train | validation
    validation_rows = panel[validation]
    choices = {}
    for name, (groups, size) in variants.items():
        weights = estimate(panel[train], inputs[train], groups[train], size)
        delta = (inputs[validation] * weights[groups[validation]]).sum(axis=1)
        forecast = apply_delta(validation_rows, validation_rows.d4_q0_alloc, delta, 1)
        choices[name] = np.abs(forecast - validation_rows.actual).sum()
        print(name, "May WAPE", 100 * choices[name] / validation_rows.actual.sum())
    name = min(choices, key=choices.get)
    groups, size = variants[name]
    weights = estimate(
        panel[before_control], inputs[before_control], groups[before_control], size
    )
    delta = (inputs * weights[groups]).sum(axis=1)
    control = panel.loc[~before_control, KEYS + ["observed", "actual"]].assign(
        delta=delta[~before_control]
    )
    anchor = pd.read_csv(incumbent, dtype={"product": str}, usecols=KEYS + ["forecast"])
    control = control.merge(anchor, on=KEYS, validate="one_to_one", how="left")
    if control.forecast.isna().any():
        raise ValueError("Expected an anchor forecast for every control row")
    control["forecast"] = apply_delta(control, control.forecast, control.delta, 1)
    control.to_csv(
        output, columns=KEYS + ["observed", "actual", "forecast"], index=False, mode="x"
    )
    print("Selected before control:", name, weights.tolist())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("directory", "sales_path", "incumbent", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
