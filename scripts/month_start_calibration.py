"""Evaluate month-start ciro calibration using only earlier closed months."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

KEYS = ["month", "product"]
AMOUNTS = ["actual_units", "forecast_units"]
METHODS = {
    "raw": (None, False),
    "recent": (3, False),
    "expanding": (None, False),
    "recent_by_volume": (3, True),
    "expanding_by_volume": (None, True),
}


def read_partition(path):
    rows = pd.read_csv(path, dtype={"month": str, "product": str})
    if rows.empty or rows[KEYS].isna().any().any() or rows.duplicated(KEYS).any():
        raise ValueError("Expected unique product-month rows")
    if not rows.month.str.fullmatch(r"\d{4}-(0[1-9]|1[0-2])").all():
        raise ValueError("Expected months in YYYY-MM format")
    if rows[AMOUNTS].isna().any().any() or rows[AMOUNTS].lt(0).any().any():
        raise ValueError("Expected nonnegative actual and forecast values")
    if not rows.high_volume.isin([0, 1]).all():
        raise ValueError("Expected the fixed high-volume cohort flag")
    return rows


def check_cohort(rows):
    months = sorted(rows.month.unique())
    if months != pd.period_range(months[0], months[-1], freq="M").astype(str).tolist():
        raise ValueError("Expected consecutive full months")
    if (
        rows.duplicated(KEYS).any()
        or not rows.groupby("month").size().eq(rows["product"].nunique()).all()
    ):
        raise ValueError("Expected the same product cohort every month")
    if rows.groupby("product").high_volume.nunique().gt(1).any():
        raise ValueError("Product volume flags must stay fixed")


def ratio(totals, fallback):
    actual, forecast = totals
    return actual / forecast if forecast > 0 else fallback


def predict(rows, method):
    window, by_volume = METHODS[method]
    if method == "raw":
        return rows.forecast_units.copy()
    predictions = []
    history = []
    for _, group in rows.groupby("month", sort=True):
        known = history if window is None else history[-window:]
        if len(known) < 2:
            factor = 1.0
        else:
            totals = pd.concat(known).groupby(level=0).sum()
            overall = ratio(totals.sum(), fallback=1.0)
            if by_volume:
                ratios = totals.apply(ratio, axis=1, fallback=overall)
                factor = group.high_volume.map((ratios + overall) / 2).clip(0.75, 1.25)
            else:
                factor = min(1.25, max(0.75, overall))
        predictions.append(group.forecast_units * factor)
        history.append(group.groupby("high_volume")[AMOUNTS].sum())
    return pd.concat(predictions).reindex(rows.index)


def score(actual, forecast):
    error = forecast - actual
    total = actual.sum()
    if not np.isfinite(error).all():
        raise ValueError("Expected finite, aligned forecasts and actual revenues")
    if total <= 0:
        raise ValueError("Expected positive actual revenue for WAPE")
    return 100 * error.abs().sum() / total, 100 * error.sum() / total


def evaluate(selection_path, control_path, output):
    selection = read_partition(selection_path)
    check_cohort(selection)
    candidates = {
        method: score(selection.actual_units, predict(selection, method)) for method in METHODS
    }
    for method, (wape, bias) in candidates.items():
        print(f"selection {method}: WAPE {wape:.4f} bias {bias:+.4f}")
    eligible = [method for method, (_, bias) in candidates.items() if abs(bias) <= 5]
    selected = min(eligible, key=lambda method: candidates[method][0], default="raw")
    print(f"Locked before reading control: {selected}")

    control = read_partition(control_path)
    if selection.month.max() >= control.month.min():
        raise ValueError("Control must follow selection")
    rows = pd.concat([selection, control], ignore_index=True)
    check_cohort(rows)
    rows["calibrated_units"] = predict(rows, selected)
    control = rows.loc[rows.month.ge(control.month.min())]
    for label, group in [("all", control), *control.groupby("month")]:
        raw_wape, raw_bias = score(group.actual_units, group.forecast_units)
        wape, bias = score(group.actual_units, group.calibrated_units)
        raw_error = (group.forecast_units - group.actual_units).abs().sum()
        calibrated_error = (group.calibrated_units - group.actual_units).abs().sum()
        saved = (raw_error - calibrated_error) / 10_000
        print(
            f"control {label}: raw {raw_wape:.4f}/{raw_bias:+.4f}, "
            f"selected {wape:.4f}/{bias:+.4f}, saved GBP {saved:.2f}"
        )
    for flag, group in control.groupby("high_volume"):
        raw_wape, _ = score(group.actual_units, group.forecast_units)
        wape, bias = score(group.actual_units, group.calibrated_units)
        print(
            f"control high_volume={flag}: raw WAPE {raw_wape:.4f}, "
            f"selected WAPE {wape:.4f} bias {bias:+.4f}"
        )
    rows[[*KEYS, "high_volume", *AMOUNTS, "calibrated_units"]].to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("selection_path", "control_path", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
