"""Test whether shared SKU demand changes improve seventh-day product forecasts."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from product_month_start_revenue import load_sales


def evaluate(sales_path, refresh):
    rows = pd.read_csv(refresh, dtype={"product": str})
    rows = rows[rows.observed_days.eq(7)].sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    daily = load_sales(sales_path, products, dates)["revenue"]
    weeks = [daily[:, i : i + 7].sum(axis=1) for i in range(0, len(dates) - 6, 7)]
    for month, group in rows.groupby("month"):
        issue = dates.get_loc(pd.Timestamp(month + "-01"))
        total = group.actual.to_numpy()
        seen = daily[:, issue : issue + 7].sum(axis=1)
        base = group.forecast.to_numpy() - seen
        np.testing.assert_allclose(
            total,
            daily[:, issue : issue + pd.Period(month).days_in_month].sum(axis=1),
            atol=1e-4,
        )
        history = np.column_stack(weeks[: issue // 7])
        mean = history[:, -12:].mean(axis=1)
        weight = np.sqrt(np.maximum(30, mean))
        # Relative log sales remove the scale of individual SKUs.
        transform = np.log1p(history / (mean[:, None] + 25))
        center = transform.mean(axis=1)
        scaled = (transform - center[:, None]) * weight[:, None]
        u, _, _ = np.linalg.svd(scaled, full_matrices=False)
        innovation = np.log1p(seen / (mean + 25)) - center
        for rank in (4, 12, 24):
            basis = u[:, :rank]
            shared = basis @ (basis.T @ (innovation * weight)) / weight
            for strength in (0.25, 0.75, 1.5):
                adjusted = base * np.exp(np.clip(strength * shared, -0.8, 0.8))
                rows.loc[group.index, f"rank{rank}_{strength}"] = (
                    seen + adjusted * base.sum() / adjusted.sum()
                )
    select = rows.month <= "2011-05"
    for name in rows.columns[6:]:
        error = rows[name] - rows.actual
        print(
            name,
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
    parser.add_argument("refresh", type=Path)
    evaluate(**vars(parser.parse_args()))
