"""Separate portfolio and allocation errors and test an early-selected allocation change."""

from pathlib import Path

import numpy as np
import pandas as pd


def prepare(rows):
    rows = rows.sort_values(["month", "product"]).copy()
    assert not rows.duplicated(["month", "product"]).any()
    assert rows.groupby("month").size().eq(2403).all()
    rows["remaining"] = rows.forecast - rows.observed
    rows["realized"] = rows.actual - rows.observed
    assert rows[["remaining", "realized"]].min().min() >= -1e-6
    rank = rows.groupby("month").remaining.rank(method="first", ascending=False)
    rows["band"] = ((rank - 1) * 10 // 2403).astype(int)
    return rows


def revise(rows, band, weight):
    chosen = rows.band.eq(band)
    group = rows.loc[chosen]
    sums = group.groupby("month")[["remaining", "observed"]].transform("sum")
    observed_plan = (group.observed * sums.remaining / sums.observed.replace(0, np.nan))
    result = rows.forecast.copy()
    result.loc[chosen] += weight * (observed_plan.fillna(group.remaining) - group.remaining)
    return result


def metrics(rows, prediction):
    error = prediction - rows.actual
    return (round(100 * error.abs().sum() / rows.actual.sum(), 5),
            round(100 * error.sum() / rows.actual.sum(), 5))


if __name__ == "__main__":
    source = Path("artifacts/evaluations")
    prior = pd.read_csv(source / "product-month-start.csv", dtype={"product": str})
    prior = prior.loc[prior.month.between("2010-12", "2011-05")].copy()
    prior["forecast"] = prior.d4_q0_alloc
    prior = prepare(prior)
    control = prepare(pd.read_csv(source / "day-seven-product-calendar-aligned.csv",
                                  dtype={"product": str}))
    assert set(prior["product"]) == set(control["product"]) and prior.month.max() < control.month.min()
    losses = (prior.forecast - prior.actual).abs().groupby(prior.band).sum()
    band = losses.idxmax()
    options = (0, .05, .1, .25, .5)
    weight = min(options, key=lambda w: (revise(prior, band, w) - prior.actual).abs().sum())
    active = weight or min(options[1:], key=lambda w: (revise(prior, band, w) - prior.actual).abs().sum())
    totals = control.groupby("month")[["remaining", "realized"]].transform("sum")
    perfect_total = control.observed + control.remaining * totals.realized / totals.remaining
    perfect_shares = control.observed + control.realized * totals.remaining / totals.realized
    print("Early band and weight", band, weight, "best nonzero", active)
    errors = (control.forecast - control.actual).abs()
    print("Control absolute GBP by band", errors.groupby(control.band).sum().round().to_dict())
    print("Selected band fraction of absolute error", errors[control.band == band].sum()/errors.sum())
    for name, pred in [("Current", control.forecast), ("Perfect total", perfect_total),
                       ("Perfect shares", perfect_shares), ("Selected", revise(control, band, weight)),
                       ("Nonzero", revise(control, band, active))]:
        print(name, metrics(control, pred))
