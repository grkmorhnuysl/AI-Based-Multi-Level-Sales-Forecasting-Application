"""Test portfolio tempo and bias corrections against the current day-seven reference."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_remaining_total import predict
from product_month_start_revenue import load_sales
from verify_day_seven_target import read_panel


def run(source, sales_path, output):
    panel = read_panel(source, "pooled")
    dates = pd.date_range("2009-12-01", "2011-11-30")
    products = panel["product"].unique()
    cash = load_sales(sales_path, products, dates)["revenue"].sum(axis=0)
    options = {"base": (0, 0)}
    for weight in (0.25, 0.5, 1):
        for bias_correction in (0, 0.025, 0.05):
            options[f"tempo_{weight}_{bias_correction}"] = (weight, bias_correction)
    options.update({"bias_0.025": (0, 0.025), "bias_0.05": (0, 0.05)})
    losses = dict.fromkeys(options, 0.0)
    biases = dict.fromkeys(options, 0.0)
    past_revenue = 0
    for month, rows in panel.groupby("month", sort=True):
        start = dates.get_loc(pd.Timestamp(month))
        horizon = dates[start].days_in_month - 7
        np.testing.assert_allclose(cash[start:start + 7].sum(), rows.observed.sum())
        np.testing.assert_allclose(cash[start:start + 7 + horizon].sum(), rows.actual.sum())
        estimate = predict(cash, dates, start + 7, horizon)
        remaining = rows.pooled - rows.observed
        relative_tempo = np.clip(estimate / remaining.sum() - 1, -0.15, 0.15)
        eligible = [
            name for name in options
            if abs(biases[name]) <= 0.05 * past_revenue
        ]
        choice = min(eligible or ["base"], key=losses.__getitem__)
        for name, (weight, bias_correction) in options.items():
            value = rows.observed + remaining * (1 + weight * relative_tempo + bias_correction)
            error = value - rows.actual
            if name == choice:
                panel.loc[rows.index, "forecast"] = value
            losses[name] += error.abs().sum()
            biases[name] += error.sum()
        past_revenue += rows.actual.sum()
        print(month, choice, round(relative_tempo, 4))
    for name in options:
        print(name, round(100 * losses[name] / past_revenue, 6), round(100 * biases[name] / past_revenue, 6))
    panel.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "sales_path", "output"):
        parser.add_argument(arg, type=Path)
    run(**vars(parser.parse_args()))
