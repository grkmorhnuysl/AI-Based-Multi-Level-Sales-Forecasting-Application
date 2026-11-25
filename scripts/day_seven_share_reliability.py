"""Update product demand shares from the first week with historical reliability."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from invoice_frequency_value_revenue import invoice_counts
from product_month_start_revenue import load_sales


def historical_updates(cash, dates, month, product_level):
    first = dates.get_loc(pd.Timestamp(month + "-01"))
    prior_months = dates[:first][dates[:first].day == 1][-12:]
    early, remainder = [], []
    for prior in prior_months:
        start = dates.get_loc(prior)
        week = cash[:, start : start + 7].sum(axis=1)
        later = cash[:, start + 7 : start + prior.days_in_month].sum(axis=1)
        scale = np.maximum(50, product_level)
        early.append(week / scale / (week.sum() / max(1, product_level.sum())))
        remainder.append(later / scale / (later.sum() / max(1, product_level.sum())))
    return np.asarray(early), np.asarray(remainder)


def evaluate(sales_path, source, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    cash = load_sales(sales_path, products, dates)["revenue"]
    invoices = invoice_counts(sales_path, products, dates)
    predictions = {}
    for month, group in rows.groupby("month"):
        start = dates.get_loc(pd.Timestamp(month + "-01"))
        end = start + pd.Period(month).days_in_month
        observed = cash[:, start : start + 7].sum(axis=1)
        np.testing.assert_allclose(observed, group.observed, atol=1e-4)
        np.testing.assert_allclose(
            cash[:, start:end].sum(axis=1), group.actual, atol=1e-4
        )
        level = cash[:, start - 84 : start].sum(axis=1) / 3
        first, remaining = historical_updates(cash, dates, month, level)
        first, remaining = np.clip(first, 0, 4), np.clip(remaining, 0, 4)
        mean = first.mean(axis=0)
        centered = first - mean
        covariance = (centered * (remaining - remaining.mean(axis=0))).sum(axis=0)
        variance = (centered**2).sum(axis=0)
        prior_strength = 3
        pooled = np.clip(covariance.sum() / max(1, variance.sum()), 0, 1)
        raw_slope = (covariance + prior_strength * pooled) / (variance + prior_strength)
        slope = np.clip(raw_slope, 0, 1)
        innovation = (
            observed / np.maximum(50, level) / (observed.sum() / level.sum()) - mean
        )
        innovation = np.clip(innovation, -1.5, 2)
        activity = invoices[:, start : start + 7].sum(axis=1)
        reliability = (activity + 1) / (activity + 4)
        baseline = group.forecast.to_numpy() - observed
        base = group.d4_q0_alloc.to_numpy() - observed
        for strength in (0.5, 1, 1.5):
            for empirical in (False, True):
                change = slope if empirical else np.full(len(level), pooled)
                predicted = np.maximum(
                    0, base + strength * change * reliability * innovation * level
                )
                predicted *= baseline.sum() / predicted.sum()
                name = f"strength{strength}_empirical{empirical}"
                predictions.setdefault(name, np.empty(len(rows)))[group.index] = (
                    observed + predicted
                )
    selection = rows.month.le("2011-05")
    for name, forecast in predictions.items():
        rows[name] = forecast
        error = forecast - rows.actual
        print(
            name,
            *[
                (
                    100 * error[mask].abs().sum() / rows.actual[mask].sum(),
                    100 * error[mask].sum() / rows.actual[mask].sum(),
                )
                for mask in (selection, ~selection)
            ],
        )
    rows.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "source", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
