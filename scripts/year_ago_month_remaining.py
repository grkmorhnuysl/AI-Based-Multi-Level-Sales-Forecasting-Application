"""Compare the current seven-day sales pace to the same calendar month a year earlier."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from product_month_start_revenue import load_sales


def evaluate(sales_path, source):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    revenue = load_sales(sales_path, products, dates)["revenue"]
    for month, group in rows.groupby("month"):
        period = pd.Period(month)
        issue = dates.get_loc(period.start_time)
        previous = dates.get_loc((period - 12).start_time)
        early = revenue[:, previous : previous + 7].sum(axis=1)
        late = revenue[:, previous + 7 : previous + (period - 12).days_in_month].sum(
            axis=1
        )
        now = group.observed.to_numpy()
        base = group.d4_q0_alloc.to_numpy() - now
        monthly = group.forecast.to_numpy() - now
        recent = revenue[:, issue - 56 : issue].sum(axis=1)
        prior = revenue[:, max(0, previous - 56) : previous].sum(axis=1)
        growth = now.sum() / early.sum()
        for strength in (0.25, 0.5, 1):
            expected_early = early * growth + 100
            growth_ratio = (now + 100) / expected_early
            if previous >= 56:
                trend = (recent + 500) / (prior + 500)
                growth_ratio = np.sqrt(growth_ratio * trend)
            seasonal = (late + 0.25 * monthly) * np.clip(
                growth_ratio, 0.25, 4
            ) ** strength
            seasonal *= monthly.sum() / seasonal.sum()
            for fraction in (0.25, 0.5, 0.75):
                rows.loc[group.index, f"year{strength}_{fraction}"] = (
                    now + (1 - fraction) * base + fraction * seasonal
                )
    select = rows.month <= "2011-05"
    for key in rows.columns[rows.columns.str.startswith("year")]:
        error = rows[key] - rows.actual
        print(
            key,
            *[
                (
                    100 * error[mask].abs().sum() / rows.actual[mask].sum(),
                    100 * error[mask].sum() / rows.actual[mask].sum(),
                )
                for mask in (select, ~select)
            ],
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sales_path", type=Path)
    parser.add_argument("source", type=Path)
    evaluate(**vars(parser.parse_args()))
