"""Use closed rolling windows to forecast the portfolio total at day seven."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_forecast_increment import KEYS
from product_month_start_revenue import load_sales


def design(cash, dates, cut, horizon):
    totals = cash[cut - 56 : cut].mean()
    scale = max(1, totals * horizon)
    feature = [1, horizon / 23]
    for window in (7, 14, 28):
        value = cash[cut - window : cut].mean()
        feature.append(np.log((value + 1) / (totals + 1)))
    year = cut - 364
    last_year = cash[year : year + horizon].mean() if year >= 0 else totals
    phase = dates[cut].day_of_year * 2 * np.pi / 365.25
    feature.extend(
        [
            np.log((last_year + 1) / (totals + 1)),
            float(year >= 0),
            np.sin(phase),
            np.cos(phase),
        ]
    )
    return np.asarray(feature), scale


def predict(cash, dates, cutoff, horizon):
    features, outcomes = [], []
    for cut in range(56, cutoff - 24 + 1, 7):
        for length in (21, 24):
            vector, scale = design(cash, dates, cut, length)
            features.append(vector)
            outcomes.append(np.log((1 + cash[cut : cut + length].sum()) / scale))
    x, outcome = np.asarray(features), np.asarray(outcomes)
    vector, scale = design(cash, dates, cutoff, horizon)
    penalty = np.diag([0, 4, 4, 4, 4, 4, 4, 4, 4])
    coefficient = np.linalg.solve(x.T @ x + penalty, x.T @ outcome)
    return np.exp(vector @ coefficient) * scale


def adjust(rows, base, estimate, strength):
    observed = rows.observed.to_numpy()
    remaining = base - observed
    old_total = remaining.sum()
    change = np.clip(estimate - old_total, -0.08 * old_total, 0.08 * old_total)
    return observed + remaining * (1 + strength * change / old_total)


def evaluate(sales_path, reference, incumbent_path, output, relative=False):
    panel = pd.read_csv(reference, dtype={"product": str}).sort_values(
        KEYS, ignore_index=True
    )
    incumbent = pd.read_csv(
        incumbent_path, dtype={"product": str}, usecols=KEYS + ["forecast"]
    )
    panel = panel.merge(
        incumbent.rename(columns={"forecast": "incumbent"}),
        on=KEYS,
        validate="one_to_one",
        how="left",
    )
    products = panel["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(panel.month.max()).end_time.normalize()
    )
    cash = load_sales(sales_path, products, dates)["revenue"].sum(axis=0)
    candidates = {
        gain: np.full(len(panel), np.nan) for gain in (0, 0.1, 0.2, 0.35, 0.5)
    }
    history, prior_ratios = [], []
    for name, rows in panel.groupby("month"):
        month = pd.Period(name, freq="M")
        start = dates.get_loc(month.start_time)
        known = rows.observed.sum()
        np.testing.assert_allclose(cash[start : start + 7].sum(), known, atol=1e-4)
        raw = rows.d4_q0_alloc.to_numpy() - rows.observed.to_numpy()
        if rows.incumbent.notna().all():
            base = rows.incumbent.to_numpy()
        else:
            scale = (np.median(history) if history else 1) * raw.sum()
            base = (
                rows.observed.to_numpy()
                + raw * ((scale + known) * 0.975 - known) / raw.sum()
            )
        total = (
            predict(cash, dates, start + 7, month.days_in_month - 7) + known
        ) * 0.975 - known
        ratio = total / (base.sum() - known)
        if len(history) >= 3:
            if relative:
                total /= np.median(prior_ratios[-6:])
            for gain, values in candidates.items():
                values[rows.index] = adjust(rows, base, total, gain)
        prior_ratios.append(ratio)
        history.append((rows.actual.sum() - known) / raw.sum())
    select = panel.month.between("2011-03", "2011-05")
    actual = panel.loc[select, "actual"].to_numpy()
    base_bias = abs(100 * (candidates[0][select] - actual).sum() / actual.sum())
    robustness = {}
    for gain, prediction in candidates.items():
        error = prediction[select] - actual
        wape = 100 * np.abs(error).sum() / actual.sum()
        bias = 100 * error.sum() / actual.sum()
        print(gain, "selection WAPE", wape, "bias", bias)
        if abs(bias) <= max(5, base_bias):
            robustness[gain] = wape
    best = min(robustness, key=robustness.get)
    print("Chosen before control:", best)
    control = panel.month.gt("2011-05")
    panel.loc[control, KEYS + ["observed", "actual"]].assign(
        forecast=candidates[best][control]
    ).to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "reference", "incumbent_path", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument(
        "--relative",
        action="store_true",
        help="Remove the usual discrepancy between the two total estimates",
    )
    evaluate(**vars(parser.parse_args()))
