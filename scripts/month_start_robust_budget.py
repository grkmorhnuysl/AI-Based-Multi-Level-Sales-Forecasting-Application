"""Calibrate a saved month-start forecast against earlier closed months."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from month_start_calibration import KEYS, score
from month_start_product_mix import SELECTION_END


def absolute_error_ratio(actual, forecast):
    valid = forecast > 0
    if not valid.any():
        raise ValueError("Expected nonzero historical forecasts")
    weights = forecast[valid]
    ratios = actual[valid] / weights
    order = np.argsort(ratios, kind="stable")
    position = np.searchsorted(weights[order].cumsum(), weights.sum() / 2)
    return ratios[order[position]]


def predict(rows, window, weight):
    before = []
    amounts = []
    for _, group in rows.groupby("month", sort=True):
        factor = 1.0
        if len(before) >= 2:
            known = pd.concat(before if window is None else before[-window:])
            actual, forecast = known.actual_units.to_numpy(), known.hurdle_units.to_numpy()
            median = absolute_error_ratio(actual, forecast)
            overall = actual.sum() / forecast.sum()
            proposed = np.clip((median + overall) / 2, 0.92, 1.08)
            factor += weight * (proposed - 1)
        amounts.append(group.hurdle_units * factor)
        before.append(group)
    return pd.concat(amounts).reindex(rows.index)


def evaluate(source, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    if rows.empty or rows.duplicated(KEYS).any():
        raise ValueError("Expected unique product-month forecasts")
    selection = rows.month.le(SELECTION_END)
    early = rows.loc[selection]
    anchor = rows.hurdle_units
    error = (early.hurdle_units - early.actual_units).abs()
    best_gain, chosen = 0, None
    for window in (3, None):
        for weight in (0.25, 0.5):
            forecast = predict(early, window, weight)
            gain = error - (forecast - early.actual_units).abs()
            by_month = gain.groupby(early.month).sum()
            wape, bias = score(early.actual_units, forecast)
            eligible = gain.sum() > max(0, by_month.max()) and abs(bias) <= 5
            print(
                f"selection {window}/{weight}: WAPE {wape:.4f}, "
                f"bias {bias:+.4f}, eligible {eligible}"
            )
            if eligible and gain.sum() > best_gain:
                best_gain, chosen = gain.sum(), (window, weight)
    print(f"Selected on earlier months: {chosen}")
    winner = predict(rows, *chosen) if chosen else anchor
    test = rows.loc[~selection]
    for name, forecast in (("reference", anchor), ("selected", winner)):
        wape, bias = score(test.actual_units, forecast.loc[~selection])
        print(f"historical {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    rows["budget_units"] = winner
    rows[[*KEYS, "actual_units", "hurdle_units", "budget_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    evaluate(**vars(parser.parse_args()))
