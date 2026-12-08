"""Walk-forward residual corrections for the 481 largest remaining forecasts."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from verify_day_seven_target import KEYS, read_panel


def invoice_share(invoices, month):
    start = pd.Timestamp(month)
    past = invoices[invoices.sale_date.between(start - pd.Timedelta(days=180), start, inclusive="left")]
    cut = past.groupby("product_id").revenue.quantile(0.9)
    week = invoices[invoices.sale_date.between(start, start + pd.Timedelta(days=7), inclusive="left")]
    large = week.revenue.where(week.revenue.gt(week.product_id.map(cut)), 0)
    return large.groupby(week.product_id).sum() / week.groupby("product_id").revenue.sum()


def run(directory, sales, output):
    panel = read_panel(directory / "day-seven-catboost-huber-increment.csv", "forecast")
    schedule = pd.read_csv(directory / "day-seven-buyer-schedule.csv", dtype={"product": str},
                           usecols=KEYS + ["buyer_schedule_5"])
    panel = panel.merge(schedule, on=KEYS, how="left", validate="one_to_one")
    if panel.buyer_schedule_5.isna().any():
        raise ValueError("Missing buyer schedule")
    invoices = pd.read_csv(sales, usecols=["sale_date", "invoice_no", "product_id", "revenue"],
                           dtype={"product_id": str, "invoice_no": str}, parse_dates=["sale_date"])
    invoices = invoices.groupby(["sale_date", "invoice_no", "product_id"], as_index=False).revenue.sum()
    history = []
    methods = ["constant", "invoice", "schedule", "combined"]
    for method in methods:
        panel[method] = panel.forecast
    panel["allocated"] = panel.forecast
    panel["quiet"] = panel.forecast
    panel["transfer"] = panel.forecast
    for month, rows in panel.groupby("month", sort=True):
        remaining = rows.forecast - rows.observed
        idx = remaining.nlargest(481).index
        top = rows.loc[idx].copy()
        share = top["product"].map(invoice_share(invoices, month)).fillna(0)
        # Fixed cutoffs. Zero includes products without an observed large invoice.
        top["invoice_bin"] = np.digitize(share, [0.001, 0.5])
        top["schedule_bin"] = np.sign(top.buyer_schedule_5)
        # Simulate the same day-seven silence in earlier closed months.
        # Weekly and fortnightly buckets estimate the chance of a sale and its
        # positive value separately, conditional on the current silent streak.
        start = pd.Timestamp(month)
        cutoff = start + pd.Timedelta(days=7)
        daily = invoices.loc[invoices.sale_date.lt(cutoff)].groupby(
            ["sale_date", "product_id"]).revenue.sum().unstack(fill_value=0)
        quiet = rows.loc[rows.observed.eq(0)]
        daily = daily.reindex(index=pd.date_range(start - pd.Timedelta(days=180),
                              cutoff - pd.Timedelta(days=1)), columns=quiet["product"], fill_value=0)
        estimates = []
        for width in [7, 14]:
            values, eligible = [], []
            for end in range(7, 180 - width + 1, width):
                eligible.append(daily.iloc[end-7:end].sum().eq(0))
                values.append(daily.iloc[end:end+width].sum())
            amounts = pd.DataFrame(values).where(pd.DataFrame(eligible))
            count = amounts.count()
            positives = amounts.gt(0).sum()
            probability = positives.div(count.where(count.gt(0)))
            magnitude = amounts.sum().div(positives.clip(lower=1))
            estimates.append(probability * magnitude * (start.days_in_month - 7) / width)
        expected = pd.concat(estimates, axis=1).mean(axis=1)
        proposed = quiet["product"].map(expected).fillna(quiet.forecast)
        panel.loc[quiet.index, "quiet"] = 0.75 * quiet.forecast + 0.25 * proposed
        if history:
            past = pd.concat(history)
            constant = past.residual.median()
            shifts = {}
            for method in ["invoice", "schedule"]:
                key = method + "_bin"
                group = past.groupby(key).residual.agg(["median", "size"])
                estimate = (group["median"] * group["size"] + 50 * constant) / (group["size"] + 50)
                shifts[method] = top[key].map(estimate).fillna(constant)
            shifts["combined"] = (shifts["invoice"] + shifts["schedule"]) / 2
            shifts["constant"] = constant
            for method, shift in shifts.items():
                panel.loc[idx, method] = np.maximum(top.observed, top.forecast + shift)
            adjusted = panel.loc[idx, "combined"] - top.observed
            if adjusted.sum() > 0:
                panel.loc[idx, "allocated"] = top.observed + adjusted * remaining.loc[idx].sum() / adjusted.sum()
            # Keep the monthly total while testing the two groups jointly.
            # Allocate released revenue by remaining forecast outside the top.
            lower = rows.index.difference(idx)
            weights = (panel.loc[lower, "quiet"] - rows.loc[lower, "observed"]).clip(lower=0)
            budget = remaining.sum() - adjusted.sum()
            if budget >= 0 and weights.sum() > 0:
                panel.loc[idx, "transfer"] = panel.loc[idx, "combined"]
                panel.loc[lower, "transfer"] = rows.loc[lower, "observed"] + weights * budget / weights.sum()
        history.append(top.assign(residual=top.actual - top.forecast))
    panel.to_csv(output, index=False, mode="x")
    for method in ["forecast", *methods, "allocated", "quiet", "transfer"]:
        err = panel[method] - panel.actual
        print(method, "WAPE", 100 * err.abs().sum() / panel.actual.sum(),
              "bias", 100 * err.sum() / panel.actual.sum(),
              "GBP saved", (panel.forecast - panel.actual).abs().sum() - err.abs().sum())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ["directory", "sales", "output"]:
        parser.add_argument(argument, type=Path)
    run(**vars(parser.parse_args()))
