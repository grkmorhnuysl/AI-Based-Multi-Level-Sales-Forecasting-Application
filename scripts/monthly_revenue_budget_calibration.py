"""Calibrate month-remaining revenue budgets using only sales available at each cutoff."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_remaining_total import design
from product_month_start_revenue import load_sales
from verify_day_seven_target import KEYS

METHODS = ("weekday", "year_calendar", "year_early", "recent_share", "ridge")
OPTIONS = [("anchor", 0.0)] + [(name, gain) for name in METHODS for gain in (0.25, 0.5, 1.0)]


def weekday_budget(cash, dates, cutoff, end):
    weekday = dates.day_of_week.to_numpy()
    history = cash[cutoff - 84 : cutoff]
    recent_weekday = weekday[cutoff - 84 : cutoff]
    weights = np.exp2(-np.arange(len(history) - 1, -1, -1) / 42)
    levels = np.bincount(recent_weekday, weights=history * weights, minlength=7)
    exposure = np.bincount(recent_weekday, weights=weights, minlength=7)
    return (levels / exposure)[weekday[cutoff:end]].sum()


def ridge_budget(cash, dates, cutoff, horizon):
    cuts = range(cutoff - horizon - (7 - horizon % 7) % 7, 55, -7)
    features, outcome = [], []
    for cut in cuts:
        row, scale = design(cash, dates, cut, horizon)
        features.append(row)
        outcome.append(np.log((1 + cash[cut : cut + horizon].sum()) / scale))
    matrix = np.asarray(features)
    penalties = np.diag([0.1, 4, 4, 4, 4, 4, 4, 4, 4])
    coefficients = np.linalg.solve(matrix.T @ matrix + penalties, matrix.T @ outcome)
    current, scale = design(cash, dates, cutoff, horizon)
    return np.exp(current @ coefficients) * scale


def budgets(cash, dates, period, day):
    start = dates.get_loc(period.start_time)
    cutoff = start + day
    end = start + period.days_in_month
    observed = cash[start:cutoff].sum()
    weekday = weekday_budget(cash, dates, cutoff, end)
    last_year = period - 12
    old_start = dates.get_loc(last_year.start_time)
    old_cut = old_start + day
    old_tail = cash[old_cut : old_start + last_year.days_in_month].sum()
    old_early = cash[old_start:old_cut].sum()
    full_history = []
    for recent in pd.period_range(period - 6, period - 1, freq="M"):
        offset = dates.get_loc(recent.start_time)
        early = cash[offset : offset + day].sum()
        rest = cash[offset + day : offset + recent.days_in_month].sum()
        full_history.append(rest / max(1, early))
    growth = (
        cash[cutoff - 56 : cutoff].sum() / max(1, cash[cutoff - 420 : cutoff - 364].sum())
        if cutoff >= 420
        else 1
    )
    early_growth = observed / max(1, old_early)
    return {
        "weekday": weekday,
        "year_calendar": old_tail * np.clip(growth, 0.5, 2),
        "year_early": old_tail * np.clip(early_growth, 0.5, 2),
        "recent_share": observed * np.median(full_history),
        "ridge": ridge_budget(cash, dates, cutoff, end - cutoff),
    }


def metrics(rows, column):
    error = rows[column] - rows.actual
    total = rows.actual.sum()
    return 100 * error.abs().sum() / total, 100 * error.sum() / total


def name(option):
    return f"{option[0]}_{option[1]}"


def run(sales_path, sweep, output, scores):
    source = pd.read_csv(
        sweep, dtype={"product": str}, usecols=[*KEYS, "observed_days", "actual", "forecast"]
    )
    source = source.sort_values(["observed_days", *KEYS], ignore_index=True)
    products = source["product"].unique()
    dates = pd.date_range("2009-12-01", pd.Period(source.month.max()).end_time.normalize())
    data = load_sales(sales_path, products, dates)["revenue"]
    cash = data.sum(axis=0)
    forecasts = []
    result_scores = []
    for day, panel in source.groupby("observed_days"):
        for month, rows in panel.groupby("month"):
            period = pd.Period(month)
            start = dates.get_loc(period.start_time)
            np.testing.assert_array_equal(rows["product"], products)
            observed = data[:, start : start + day].sum(axis=1)
            actual = data[:, start : start + period.days_in_month].sum(axis=1)
            np.testing.assert_allclose(actual, rows.actual, atol=1e-4)
            remaining = (rows.forecast.to_numpy() - observed).clip(min=0)
            expected = budgets(cash, dates, period, day)
            scale = {
                method: np.clip(value / remaining.sum(), 0.75, 1.25)
                for method, value in expected.items()
            }
            scale["anchor"] = 1.0
            panel.loc[rows.index, "observed"] = observed
            for option in OPTIONS:
                method, gain = option
                panel.loc[rows.index, name(option)] = observed + remaining * (
                    1 + gain * (scale[method] - 1)
                )
        early = panel.loc[panel.month.lt("2011-06")]
        later = panel.loc[panel.month.ge("2011-06")]
        if early.month.nunique() != 6 or later.month.nunique() != 6:
            raise ValueError("Expected six months in each partition")
        early_scores = {option: metrics(early, name(option)) for option in OPTIONS}
        eligible = [option for option in OPTIONS if abs(early_scores[option][1]) <= 5]
        chosen = (
            min(eligible, key=lambda option: early_scores[option][0]) if eligible else OPTIONS[0]
        )
        panel["selected"] = panel[name(chosen)]
        for option in OPTIONS:
            historical_wape, historical_bias = metrics(later, name(option))
            selection_wape, selection_bias = early_scores[option]
            result_scores.append(
                (
                    day,
                    name(option),
                    option == chosen,
                    selection_wape,
                    selection_bias,
                    historical_wape,
                    historical_bias,
                )
            )
        forecasts.append(panel)
    result = pd.DataFrame(
        result_scores,
        columns=[
            "day",
            "model",
            "selected",
            "selection_wape",
            "selection_bias",
            "historical_wape",
            "historical_bias",
        ],
    )
    result.to_csv(scores, mode="x", index=False)
    pd.concat(forecasts, ignore_index=True).to_csv(output, mode="x", index=False)
    print(result.loc[result.selected].to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("sales_path", "sweep", "output", "scores"):
        parser.add_argument(field, type=Path)
    run(**vars(parser.parse_args()))
