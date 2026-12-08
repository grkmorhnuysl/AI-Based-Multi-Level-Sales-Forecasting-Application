"""Test renewal timing for large invoices as an incremental day-seven signal."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import log_ndtr
from verify_day_seven_target import KEYS, read_panel


def large_invoice_signal(invoices, cutoff, horizon, products):
    start = cutoff - pd.Timedelta(days=7)
    earlier = invoices.loc[invoices.sale_date.between(start - pd.Timedelta(days=180), start, inclusive="left")]
    threshold = earlier.groupby("product_id").revenue.quantile(0.9).clip(lower=20)
    known = invoices.loc[invoices.sale_date.between(cutoff - pd.Timedelta(days=180), cutoff, inclusive="left")].copy()
    known["excess"] = (known.revenue - known.product_id.map(threshold)).clip(lower=0)
    events = known.loc[known.excess.gt(0)].groupby(["product_id", "sale_date"], as_index=False).excess.sum()
    events = events.sort_values("sale_date")
    events["gap"] = np.log(events.groupby("product_id").sale_date.diff().dt.days)
    history = events.groupby("product_id").agg(
        count=("sale_date", "size"), last=("sale_date", "max"),
        typical=("excess", "median"), gap=("gap", "mean"), spread=("gap", "std"),
    )
    history = history.loc[history["count"].ge(3)].copy()
    age = (cutoff - history["last"]).dt.days
    interval = np.exp(history.gap)
    deviation = np.sqrt((history.spread.pow(2) * (history["count"] - 2) + 3 * 0.9**2) /
                        (history["count"] + 1)).clip(lower=0.4)
    log_survival = log_ndtr((history.gap - np.log(age)) / deviation)
    log_future = log_ndtr((history.gap - np.log(age + horizon)) / deviation)
    renewal = -np.expm1(np.minimum(0, log_future - log_survival))
    renewal *= np.exp(-np.maximum(0, age / interval - 2) / 3)
    frequency = history["count"] * horizon / 180
    timing_shift = (renewal - (-np.expm1(-frequency))) * history.typical
    return timing_shift.reindex(products, fill_value=0).to_numpy()


def run(source, selection, sales, output):
    control = read_panel(source, "forecast").rename(columns={"forecast": "anchor"})
    first_control = control.month.min()
    earlier = pd.read_csv(selection, dtype={"product": str}, usecols=KEYS + ["observed", "actual", "d4_q0_alloc"])
    earlier = earlier.loc[earlier.month.lt(first_control)].rename(columns={"d4_q0_alloc": "anchor"})
    panel = pd.concat([earlier, control], ignore_index=True).sort_values(KEYS)
    invoices = pd.read_csv(
        sales, usecols=["sale_date", "product_id", "invoice_no", "revenue"],
        dtype={"product_id": str, "invoice_no": str}, parse_dates=["sale_date"],
    )
    invoices = invoices.loc[invoices.product_id.isin(control["product"])]
    invoices = invoices.groupby(["product_id", "sale_date", "invoice_no"], as_index=False).revenue.sum()
    options = [(0, 0.0)] + [(count, gain) for count in (100, 481, 2403) for gain in (0.25, 0.5, 1)]
    losses = dict.fromkeys(options, 0.0)
    chosen = None
    for month, rows in panel.groupby("month", sort=True):
        if month == first_control:
            chosen = min(options, key=losses.get)
            print("Chosen on earlier months:", chosen)
            losses = dict.fromkeys(options, 0.0)
        issue = pd.Timestamp(month)
        signal = large_invoice_signal(invoices, issue + pd.Timedelta(days=7), issue.days_in_month - 7, rows["product"])
        base = rows.anchor - rows.observed
        rank = base.rank(method="first", ascending=False)
        for count, gain in options:
            revised = (base + np.where(rank.le(count), signal, 0) * gain).clip(lower=0)
            forecast = rows.observed + revised * base.sum() / revised.sum()
            losses[count, gain] += (forecast - rows.actual).abs().sum()
            if (count, gain) == chosen:
                panel.loc[rows.index, "forecast"] = forecast
    result = panel.loc[panel.month.ge(first_control)]
    print({str(option): round(100 * error / result.actual.sum(), 6) for option, error in losses.items()})
    result.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "selection", "sales", "output"):
        parser.add_argument(arg, type=Path)
    run(**vars(parser.parse_args()))
