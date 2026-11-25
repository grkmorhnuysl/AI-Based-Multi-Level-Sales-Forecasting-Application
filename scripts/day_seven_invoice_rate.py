"""Predict day-seven remaining sales with a discounted Gamma-Poisson invoice-rate model."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from invoice_frequency_value_revenue import invoice_counts
from product_month_start_revenue import load_sales


def weekday_profile(values, dates):
    days = dates.day_of_week.to_numpy()
    weekly = np.column_stack([values[:, days == day].mean(axis=1) for day in range(7)])
    aggregate = weekly.sum(axis=0)
    cohort = aggregate / max(1, aggregate.mean())
    volume = weekly.mean(axis=1, keepdims=True)
    return (weekly + 2 * cohort) / (volume + 2)


def latent_rate(count, weekday, dates, cutoff, end, half_life):
    age = np.arange(cutoff - 1, -1, -1)
    discount = 0.5 ** (age / half_life)
    weeks = dates.day_of_week.to_numpy()
    historical = weekday[:, weeks[:cutoff]]
    future = weekday[:, weeks[cutoff:end]].sum(axis=1)
    density_prior = count[:, :cutoff].mean(axis=1)
    posterior = (count[:, :cutoff] @ discount + 14 * density_prior) / (
        historical @ discount + 14
    )
    return posterior * future


def evaluate(sales_path, source, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    cash = load_sales(sales_path, products, dates)["revenue"]
    count = invoice_counts(sales_path, products, dates)
    result = {}
    for month, group in rows.groupby("month"):
        period = pd.Period(month)
        start = dates.get_loc(period.start_time)
        cutoff = start + 7
        end = start + period.days_in_month
        known = cash[:, start:cutoff].sum(axis=1)
        np.testing.assert_allclose(known, group.observed, atol=1e-4)
        np.testing.assert_allclose(
            cash[:, start:end].sum(axis=1), group.actual, atol=1e-4
        )
        early = slice(max(0, cutoff - 28), cutoff)
        long = slice(max(0, cutoff - 168), cutoff)
        old = cash[:, long].sum(axis=1) / np.maximum(1, count[:, long].sum(axis=1))
        size = (cash[:, early].sum(axis=1) + 5 * old) / (
            count[:, early].sum(axis=1) + 5
        )
        profile = weekday_profile(count[:, long], dates[long])
        anchor = group.d4_q0_alloc.to_numpy() - known
        reference = group.forecast.to_numpy() - known
        season = np.ones(len(products))
        year = period - 12
        if year.start_time >= dates[0]:
            index = dates.get_loc(year.start_time)
            prior = count[:, max(0, index - 56) : index + 7]
            annual = count[:, index + 7 : index + year.days_in_month].mean(axis=1)
            typical = prior.mean(axis=1)
            season = np.clip((annual + 0.2) / (typical + 0.2), 0.35, 3)
        for half_life in (14, 28, 56):
            expected = latent_rate(count, profile, dates, cutoff, end, half_life)
            for power in (0, 0.5):
                raw = size * expected * season**power
                balanced = raw * reference.sum() / raw.sum()
                for tag, value in (
                    ("raw", raw),
                    ("allocated", balanced),
                    ("blend", (balanced + anchor) / 2),
                ):
                    name = f"h{half_life}_season{power}_{tag}"
                    result.setdefault(name, np.empty(len(rows)))[group.index] = (
                        known + value
                    )
    selection = rows.month.le("2011-05")
    for name, forecast in result.items():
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
