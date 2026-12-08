"""Backtest empirical recovery after an unusually long sales gap."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from product_month_start_revenue import load_sales
from verify_day_seven_target import KEYS, read_panel


def silence_state(cash, cutoff):
    prior = cash[:, cutoff - 91:cutoff - 7]
    frequency = (prior > 0).sum(axis=1)
    daily = (prior.sum(axis=1) + 84) / 84
    recent = cash[:, cutoff - 21:cutoff] > 0
    gap = np.where(recent.any(axis=1), recent[:, ::-1].argmax(axis=1), 21)
    frequency_bin = np.digitize(frequency, [4, 12, 30, 55])
    gap_bin = np.digitize(gap, [3, 7, 14])
    return frequency_bin, gap_bin, daily


def recovery_multiplier(cash, start, cutoff):
    examples = []
    for historic_cutoff in range(91, start - 24 + 1, 7):
        frequency, silence, daily = silence_state(cash, historic_cutoff)
        outcome = cash[:, historic_cutoff:historic_cutoff + 24].sum(axis=1)
        examples.append(pd.DataFrame({
            "frequency": frequency, "gap": silence, "ratio": outcome / (daily * 24),
        }))
    if not examples:
        return np.ones(cash.shape[0])
    historical = pd.concat(examples, ignore_index=True)
    normal = historical.groupby("frequency").ratio.median()
    recovery = historical.groupby(["frequency", "gap"]).ratio.agg(["median", "size"])
    median = recovery.index.get_level_values("frequency").map(normal)
    factors = ((recovery["median"] + 0.1) / (median + 0.1)).clip(0.3, 1.3)
    factors = 1 + (factors - 1) * recovery["size"] / (recovery["size"] + 50)
    frequency, gap, _ = silence_state(cash, cutoff)
    key = pd.MultiIndex.from_arrays([frequency, gap])
    return np.where((frequency >= 2) & (gap >= 2), factors.reindex(key, fill_value=1), 1)


def run(source, selection, sales_path, output):
    control = read_panel(source, "forecast").rename(columns={"forecast": "anchor"})
    first_control = control.month.min()
    early = pd.read_csv(selection, dtype={"product": str}, usecols=KEYS + ["observed", "actual", "d4_q0_alloc"])
    early = early.loc[early.month.lt(first_control)].rename(columns={"d4_q0_alloc": "anchor"})
    panel = pd.concat([early, control], ignore_index=True).sort_values(KEYS)
    products = control["product"].unique()
    dates = pd.date_range("2009-12-01", pd.Period(control.month.max()).end_time.normalize())
    cash = load_sales(sales_path, products, dates)["revenue"]
    options = [(0, 0.0)] + [(count, weight) for count in (100, 481, 2403) for weight in (0.25, 0.5, 1)]
    errors = dict.fromkeys(options, 0.0)
    chosen = None
    for month, rows in panel.groupby("month", sort=True):
        np.testing.assert_array_equal(rows["product"], products)
        date = pd.Timestamp(month)
        start = dates.get_loc(date)
        cutoff = start + 7
        horizon = date.days_in_month - 7
        np.testing.assert_allclose(cash[:, start:cutoff].sum(axis=1), rows.observed, atol=1e-4)
        np.testing.assert_allclose(cash[:, start:cutoff + horizon].sum(axis=1), rows.actual, atol=1e-4)
        factors = recovery_multiplier(cash, start, cutoff)
        if month == first_control:
            chosen = min(options, key=errors.get)
            print("Chosen on earlier months:", chosen)
            errors = dict.fromkeys(options, 0.0)
        base = rows.anchor - rows.observed
        rank = base.rank(method="first", ascending=False)
        for count, weight in options:
            revised = base * (1 + weight * np.where(rank.le(count), factors - 1, 0))
            forecast = rows.observed + revised * base.sum() / revised.sum()
            errors[count, weight] += (forecast - rows.actual).abs().sum()
            if (count, weight) == chosen:
                panel.loc[rows.index, "forecast"] = forecast
        if chosen is not None:
            print(month, "eligible", np.count_nonzero(factors != 1), flush=True)
    result = panel.loc[panel.month.ge(first_control)]
    print({str(option): round(100 * error / result.actual.sum(), 6) for option, error in errors.items()})
    result.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "selection", "sales_path", "output"):
        parser.add_argument(arg, type=Path)
    run(**vars(parser.parse_args()))
