"""Use the sales history of products sharing a stock-code root."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from product_month_start_revenue import load_sales


def group_products(products):
    codes = pd.Series(products)
    root = codes.str.extract(r"^(\d{5})[A-Z]*$", expand=False).fillna(codes)
    group = pd.factorize(root)[0]
    size = np.bincount(group)
    return group, size[group] > 1


def family_sum(group, values):
    return np.bincount(group, weights=values)[group]


def month_features(cash, units, start, group, variants):
    columns = []
    for values in (cash, units):
        for left, right in (
            (start, start + 7),
            (start - 28, start),
            (start - 84, start),
        ):
            volume = values[:, left:right].sum(axis=1)
            total = family_sum(group, volume)
            columns.extend([volume / np.maximum(1, total), np.log1p(total - volume)])
    return np.column_stack(columns) * variants[:, None]


def variant_adjustment(cash, start, group, variants, anchor, gain):
    first = cash[:, start : start + 7].sum(axis=1)
    past = cash[:, start - 84 : start].sum(axis=1) / 12
    signal = np.clip(np.log((first + 10) / (past + 10)), -1, 1)
    weights = np.where(variants, anchor * np.exp(gain * signal), anchor)
    before, after = family_sum(group, anchor), family_sum(group, weights)
    factor = np.divide(before, after, out=np.ones_like(before), where=after > 0)
    return weights * factor


def market_features(market, start, group, scored):
    columns = []
    for attribute in ("revenue", "quantity"):
        for left, right in (
            (start, start + 7),
            (start - 28, start),
            (start - 84, start),
        ):
            totals = market[attribute][:, left:right].sum(axis=1)
            totals[scored] = 0
            volume = family_sum(group, totals)[scored]
            active = family_sum(group, totals > 0)[scored]
            columns.extend([np.log1p(volume), np.log1p(active)])
    return np.column_stack(columns)


def evaluate(sales_path, source, output, include_market=False):
    panel = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = panel["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(panel.month.max()).end_time.normalize()
    )
    population = pd.Index(products)
    if include_market:
        codes = pd.read_csv(
            sales_path, usecols=["product_id"], dtype={"product_id": str}
        )
        population = population.union(codes.product_id.dropna().unique(), sort=False)
    sales = load_sales(sales_path, population, dates)
    scored = population.get_indexer(products)
    cash, units = sales["revenue"][scored], sales["quantity"][scored]
    groups, variants = group_products(products)
    market_groups, _ = group_products(population)
    features = np.empty((len(panel), 24 if include_market else 12))
    outputs = {gain: np.empty(len(panel)) for gain in (0.15, 0.35, 0.65)}
    for month, rows in panel.groupby("month"):
        start = dates.get_loc(pd.Timestamp(month + "-01"))
        seen = rows.observed.to_numpy()
        np.testing.assert_allclose(
            cash[:, start : start + 7].sum(axis=1), seen, atol=1e-4
        )
        anchor = rows.d4_q0_alloc.to_numpy() - seen
        own = month_features(cash, units, start, groups, variants)
        if include_market:
            own = np.column_stack(
                [own, market_features(sales, start, market_groups, scored)]
            )
        features[rows.index] = own
        for gain, values in outputs.items():
            values[rows.index] = seen + variant_adjustment(
                cash, start, groups, variants, anchor, gain
            )
    for index, column in enumerate(features.T):
        panel[f"family_feature_{index}"] = column
    for gain, values in outputs.items():
        panel[f"family_variant_{gain}"] = values
    panel.to_csv(output, index=False, mode="x")
    print("Products in shared stock-code roots:", int(variants.sum()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "source", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument(
        "--include-market",
        action="store_true",
        help="Measure related products outside the scoring cohort",
    )
    evaluate(**vars(parser.parse_args()))
