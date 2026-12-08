"""Estimate SKU-specific persistence of invoice frequency and invoice value."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from invoice_frequency_value_revenue import invoice_counts
from product_month_start_revenue import load_sales
from verify_day_seven_target import KEYS, read_panel


def invoice_effects(cash, invoices, cutoff):
    weeks = min(52, cutoff // 7)
    count = invoices[:, cutoff - 7 * weeks:cutoff].reshape(len(cash), weeks, 7).sum(axis=2)
    value = cash[:, cutoff - 7 * weeks:cutoff].reshape(len(cash), weeks, 7).sum(axis=2)
    baseline_ticket = (value[:, :-1].sum(axis=1) + 25) / (count[:, :-1].sum(axis=1) + 1)
    log_count = np.log1p(count)
    log_ticket = np.log((value + 2 * baseline_ticket[:, None]) / (count + 2))
    result = []
    for sequence in (log_count, log_ticket):
        sample = sequence[:, :-1]
        center = np.median(sample, axis=1)
        centered = (sample - center[:, None]).clip(-1.5, 1.5)
        early = centered[:, :-3]
        future = sum(centered[:, k:centered.shape[1] - 3 + k] for k in (1, 2, 3)) / 3
        exposure = (early**2).sum(axis=1)
        correlation = ((early * future).sum(axis=1) + 0.2) / (exposure + 2)
        change = (sequence[:, -1] - center).clip(-1.5, 1.5)
        result.append(change * (correlation.clip(-0.5, 0.8) - 0.1))
    return {
        "count": np.expm1(result[0].clip(-0.3, 0.3)),
        "ticket": np.expm1(result[1].clip(-0.3, 0.3)),
        "both": np.expm1((result[0] + result[1]).clip(-0.3, 0.3)),
    }


def run(source, selection, sales, output, selection_column="d4_q0_alloc"):
    control = read_panel(source, "forecast").rename(columns={"forecast": "anchor"})
    split = control.month.min()
    archive = pd.read_csv(selection, dtype={"product": str}, usecols=KEYS + ["observed", "actual", selection_column])
    archive = archive.loc[archive.month.ge("2010-12") & archive.month.lt(split)].rename(
        columns={selection_column: "anchor"}
    )
    if archive.empty or not np.isfinite(archive.anchor).all() or archive.duplicated(KEYS).any():
        raise ValueError("Expected uniquely keyed, complete earlier forecasts")
    panel = pd.concat([archive, control], ignore_index=True).sort_values(KEYS)
    products = control["product"].unique()
    dates = pd.date_range("2009-12-01", pd.Period(control.month.max()).end_time.normalize())
    cash = load_sales(sales, products, dates)["revenue"]
    invoices = invoice_counts(sales, products, dates)
    options = [("base", 0, 0)] + [
        (kind, count, gain) for kind in ("count", "ticket", "both")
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
        start = dates.get_loc(pd.Timestamp(month))
        cutoff = start + 7
        np.testing.assert_allclose(cash[:, start:cutoff].sum(axis=1), rows.observed, atol=1e-4)
        effects = invoice_effects(cash, invoices, cutoff)
        base = rows.anchor - rows.observed
        rank = base.rank(method="first", ascending=False)
        for option in options:
            kind, count, gain = option
            adjusted = base * (1 + gain * np.where(rank.le(count), effects[kind], 0)) if gain else base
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
    parser.add_argument("--selection-column", default="d4_q0_alloc")
    run(**vars(parser.parse_args()))
