"""Compare ordinary and robust local-level updates on weekly product sales."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from product_month_start_revenue import load_sales
from verify_day_seven_target import KEYS, read_panel


def levels(cash, cutoff, horizon):
    weeks = min(52, cutoff // 7)
    summed = cash[:, cutoff - weeks * 7:cutoff].reshape(len(cash), weeks, 7).sum(axis=2)
    typical = np.maximum(15, np.median(summed[:, :-1], axis=1))
    log_weekly = np.log1p(summed / typical[:, None])
    variance = np.maximum(0.05, np.mean(np.diff(log_weekly[:, :-1], axis=1)**2, axis=1) / 2)
    level_ordinary = log_weekly[:, :4].mean(axis=1)
    level_robust = level_ordinary.copy()
    uncertainty = variance.copy()
    for ix, period in enumerate(log_weekly[:, 4:].T, start=4):
        uncertainty += 0.08 * variance
        gain = uncertainty / (uncertainty + variance)
        residual = period - level_robust
        edge = 1.5 * np.sqrt(uncertainty + variance)
        # Large surprises can still shift the level when they persist across weeks.
        level_robust += gain * residual.clip(-edge, edge)
        level_ordinary += gain * (period - level_ordinary)
        uncertainty *= 1 - gain
        if ix == weeks - 2:
            before_last = level_robust.copy()
    factor = typical * horizon / 7
    ordinary, robust, prior = [np.expm1(level) * factor for level in (level_ordinary, level_robust, before_last)]
    return {
        "level": robust,
        "outliers": robust - ordinary,
        "week": robust - prior,
    }


def run(source, selection, sales, output, outliers_only=False, selection_column="d4_q0_alloc"):
    control = read_panel(source, "forecast").rename(columns={"forecast": "anchor"})
    split = control.month.min()
    archive = pd.read_csv(selection, dtype={"product": str}, usecols=KEYS + ["observed", "actual", selection_column])
    archive = archive.loc[archive.month.ge("2010-12") & archive.month.lt(split)].rename(
        columns={selection_column: "anchor"}
    )
    if archive.empty or archive.duplicated(KEYS).any() or not np.isfinite(archive.anchor).all():
        raise ValueError("Expected complete and unique earlier monthly forecasts")
    panel = pd.concat([archive, control], ignore_index=True).sort_values(KEYS)
    products = control["product"].unique()
    dates = pd.date_range("2009-12-01", pd.Period(control.month.max()).end_time.normalize())
    cash = load_sales(sales, products, dates)["revenue"]
    kinds = ("outliers",) if outliers_only else ("level", "outliers", "week")
    options = [("base", 0, 0)] + [
        (kind, count, gain) for kind in kinds
        for count in (100, 481, 2403) for gain in (0.25, 0.5, 1)
    ]
    errors = dict.fromkeys(options, 0.0)
    locked = None
    for month, rows in panel.groupby("month", sort=True):
        if month == split:
            locked = min(options, key=errors.get)
            print("Chosen on earlier months:", locked)
            errors = dict.fromkeys(options, 0.0)
        np.testing.assert_array_equal(rows["product"], products)
        date = pd.Timestamp(month)
        start = dates.get_loc(date)
        cutoff = start + 7
        horizon = date.days_in_month - 7
        np.testing.assert_allclose(cash[:, start:cutoff].sum(axis=1), rows.observed, atol=1e-4)
        np.testing.assert_allclose(cash[:, start:cutoff + horizon].sum(axis=1), rows.actual, atol=1e-4)
        effects = levels(cash, cutoff, horizon)
        base = rows.anchor - rows.observed
        effects["level"] = effects["level"] * base.sum() / effects["level"].sum() - base
        rank = base.rank(method="first", ascending=False)
        for option in options:
            kind, count, gain = option
            adjusted = (base + gain * np.where(rank.le(count), effects[kind], 0)).clip(lower=0) if gain else base
            forecast = rows.observed + adjusted * base.sum() / adjusted.sum()
            errors[option] += (forecast - rows.actual).abs().sum()
            if option == locked:
                panel.loc[rows.index, "forecast"] = forecast
    result = panel.loc[panel.month.ge(split)]
    print(sorted((round(100 * error / result.actual.sum(), 6), option)
                 for option, error in errors.items())[:6])
    result.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "selection", "sales", "output"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--outliers-only", action="store_true")
    parser.add_argument("--selection-column", default="d4_q0_alloc")
    run(**vars(parser.parse_args()))
