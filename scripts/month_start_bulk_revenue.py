"""Backtest the separate effects of recent large invoices and seasonal order frequency."""

from functools import partial

import numpy as np
import pandas as pd
from app.product_window_revenue import (
    experiment_parser,
    load_reference,
    month_start,
    next_month,
    run,
)

RECENT_DAYS = 56
ESTIMATION_DAYS = 168


def load_invoices(source, products, start):
    lines = pd.read_csv(
        source,
        usecols=["product_id", "sale_date", "invoice_no", "revenue"],
        dtype={"product_id": str, "invoice_no": str},
    )
    lines["product"] = lines.product_id.map(
        {product: index for index, product in enumerate(products)}
    )
    lines = lines.dropna(subset=["product"]).copy()
    lines["day"] = (pd.to_datetime(lines.sale_date) - pd.Timestamp(start)).dt.days
    known = lines.loc[lines.day.ge(0)]
    return known.groupby(["product", "day", "invoice_no"], as_index=False).revenue.sum()


def excess_invoice_revenue(invoices, cutoff, days, products):
    recent_start = cutoff - RECENT_DAYS
    history_start = recent_start - ESTIMATION_DAYS
    available = invoices.loc[invoices.day.ge(history_start) & invoices.day.lt(cutoff)].copy()
    old = available.day.lt(recent_start)
    history = available[old].groupby("product").revenue
    index = pd.RangeIndex(products)
    cap = np.maximum(4 * history.median(), 1.5 * history.quantile(0.95)).reindex(index)
    cap = cap.where(history.size().reindex(index, fill_value=0).ge(8), np.inf).fillna(np.inf)
    available["excess"] = np.maximum(0, available.revenue - available["product"].map(cap))
    old_excess = available[old].groupby("product").excess.sum().reindex(index, fill_value=0)
    recent_excess = available[~old].groupby("product").excess.sum().reindex(index, fill_value=0)
    excess_rate = np.maximum(
        0, recent_excess.to_numpy() / RECENT_DAYS - old_excess.to_numpy() / ESTIMATION_DAYS
    )
    return excess_rate * days * 10000


def seasonal_frequency(windows, month):
    first = month_start(month)
    prior_year = first.replace(year=first.year - 1)
    start = (prior_year - windows.start).days
    if start < RECENT_DAYS:
        return np.ones(len(windows.revenue))
    end = (next_month(prior_year.strftime("%Y-%m")) - windows.start).days
    invoices = windows.totals[2]
    expected = (invoices[:, start] - invoices[:, start - RECENT_DAYS]) * (end - start) / RECENT_DAYS
    actual = invoices[:, end] - invoices[:, start]
    portfolio = (actual.sum() + 1) / (expected.sum() + 1)
    return np.clip((actual + 8 * portfolio) / (expected + 8) / portfolio, 0.3, 3)


def generate_bulk(windows, months, products, *, source, selection, control):
    references = np.vstack([load_reference(path)[-1] for path in (selection, control)])
    invoices = load_invoices(source, products, windows.start)
    forecasts = {}
    for month, reference in zip(months, references, strict=True):
        first = month_start(month)
        cutoff = (first - windows.start).days
        days = (next_month(month) - first).days
        excess = excess_invoice_revenue(invoices, cutoff, days, len(products))
        ratio = seasonal_frequency(windows, month)
        candidates = {}
        for amount in (0.5, 1):
            ordinary = reference - np.minimum(0.75 * reference, amount * excess)
            candidates[f"large_order_discount_{amount}"] = ordinary
            for exponent in (0.25, 0.5, 1):
                candidates[f"joint_{amount}_{exponent}"] = ordinary * ratio**exponent
        for exponent in (0.25, 0.5, 1):
            candidates[f"seasonal_invoice_counts_{exponent}"] = reference * ratio**exponent
        forecasts[month] = candidates
    return forecasts


if __name__ == "__main__":
    args = experiment_parser(__doc__).parse_args()
    run(
        args,
        generate=partial(
            generate_bulk, source=args.csv, selection=args.selection, control=args.control
        ),
    )
