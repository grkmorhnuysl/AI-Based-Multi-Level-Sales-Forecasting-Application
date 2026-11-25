"""Estimate remaining sales from past states for recurring buyer-product pairs."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_buyer_tiers import TIERS, buyer_tiers
from product_month_start_revenue import build_month, load_sales

PAIR = ["customer_id", "product_id"]


def buyer_activity(buyers, months):
    early = buyers[buyers.sale_date.dt.day.le(7)].copy()
    early["month"] = early.sale_date.dt.to_period("M")
    return (
        early.groupby(["customer_id", "month"])
        .size()
        .unstack(fill_value=0)
        .reindex(columns=months, fill_value=0)
    )


def state_features(lines, buyers, products, month, scale):
    periods = pd.period_range(month - 12, month - 1, freq="M")
    start = month.start_time
    cutoff = start + pd.Timedelta(days=7)
    use = lines[
        lines.sale_date.between(periods[0].start_time, cutoff, inclusive="left")
    ].copy()
    use["month"] = use.sale_date.dt.to_period("M")
    past = use[use.month.lt(month)]
    monthly = (
        past.groupby([*PAIR, "month"])
        .revenue.sum()
        .unstack(fill_value=0)
        .reindex(columns=periods, fill_value=0)
    )
    monthly = monthly.loc[(monthly > 0).sum(axis=1).ge(2)]
    early_sales = (
        use[use.sale_date.dt.day.le(7)]
        .groupby([*PAIR, "month"])
        .revenue.sum()
        .unstack(fill_value=0)
    )
    early = (
        early_sales.reindex(
            index=monthly.index, columns=[*periods, month], fill_value=0
        )
        .fillna(0)
        .to_numpy()
    )
    pair_buyers = monthly.index.get_level_values("customer_id")
    first_week = (
        buyer_activity(buyers, [*periods, month])
        .reindex(pair_buyers, fill_value=0)
        .to_numpy()
        > 0
    )
    states = first_week.astype(np.int8) + (early > 0)
    known = np.maximum(0, monthly.to_numpy() - early[:, :-1])
    active = np.maximum.accumulate(monthly.to_numpy() > 0, axis=1)
    age = np.arange(len(periods) - 1, -1, -1)
    weights = active * np.exp2(-age / 4)
    mean = (known * weights).sum(axis=1) / weights.sum(axis=1)
    stratum = (states[:, :-1] == states[:, -1:]) * weights
    conditional = ((known * stratum).sum(axis=1) + 3 * mean) / (stratum.sum(axis=1) + 3)

    tiers = buyer_tiers(buyers, start)
    high = pair_buyers.map(tiers) == TIERS[0]
    output = []
    for eligible in (np.ones(len(monthly), dtype=bool), np.asarray(high)):
        for value in (
            mean,
            conditional,
            mean * (states[:, -1] == 2),
            mean * (states[:, -1] == 1),
        ):
            aggregated = (
                pd.Series(np.where(eligible, value, 0), index=monthly.index)
                .groupby(level="product_id")
                .sum()
            )
            output.append(
                np.log1p(aggregated.reindex(products, fill_value=0).to_numpy() / scale)
            )
    return np.column_stack(output)


def evaluate(sales_path, source, output):
    panel = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = panel["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(panel.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    raw = pd.read_csv(
        sales_path,
        usecols=[*PAIR, "sale_date", "revenue"],
        dtype={name: str for name in PAIR},
        parse_dates=["sale_date"],
    ).dropna(subset=["customer_id"])
    buyers = raw.groupby(["customer_id", "sale_date"], as_index=False).revenue.sum()
    visits = (
        raw[raw.product_id.isin(products)]
        .groupby([*PAIR, "sale_date"], as_index=False)
        .revenue.sum()
    )
    data = np.empty((len(panel), 8))
    for name, rows in panel.groupby("month"):
        month = pd.Period(name, freq="M")
        start = dates.get_loc(month.start_time)
        _, scale, seen, actual = build_month(sales, dates, start, 7)
        np.testing.assert_allclose(seen, rows.observed, atol=1e-4)
        np.testing.assert_allclose(seen + actual, rows.actual, atol=1e-4)
        known_buyers = buyers[
            buyers.sale_date.lt(month.start_time + pd.Timedelta(days=7))
            & buyers.sale_date.ge((month - 12).start_time)
        ]
        data[rows.index] = state_features(visits, known_buyers, products, month, scale)
    for index, values in enumerate(data.T):
        panel[f"buyer_state_{index}"] = values
    panel.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "source", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
