"""Compare observed prices within recurring buyer and order-size groups."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_buyer_tiers import TIERS, buyer_tiers


def features(lines, buyers, products, month):
    start = month.start_time
    cutoff = start + pd.Timedelta(days=7)
    tiers = buyer_tiers(buyers, start)
    known = lines[
        lines.sale_date.between(start - pd.Timedelta(days=84), cutoff, inclusive="left")
    ].copy()
    known["tier"] = known.customer_id.map(tiers).fillna(TIERS[2])
    past = known[known.sale_date.lt(start)]
    recent = known[known.sale_date.ge(start)]
    keys = ["product_id", "lot"]
    tier_keys = [*keys, "tier"]
    default = past.groupby(keys).log_price.median().rename("regular")
    specific = past.groupby(tier_keys).log_price.agg(["size", "median"])
    specific = specific.loc[specific["size"].ge(3), "median"].rename("specific")
    current = recent.join(default, on=keys).join(specific, on=tier_keys)
    current["adjustment"] = (
        current.log_price - current.specific.fillna(current.regular)
    ).clip(-0.7, 0.7)
    current["weighted_delta"] = current.quantity * current.adjustment.fillna(0)
    current["discount"] = current.quantity.where(current.adjustment.lt(-0.05), 0)
    current["premium"] = current.quantity.where(current.adjustment.gt(0.05), 0)
    current["covered"] = current.quantity.where(current.specific.notna(), 0)
    buyer = current.customer_id.fillna("invoice:" + current.invoice_no)
    current["changed_buyer"] = buyer.where(current.adjustment.abs().gt(0.05))
    summary = current.groupby(["product_id", "tier"]).agg(
        volume=("quantity", "sum"),
        weighted_delta=("weighted_delta", "sum"),
        discount=("discount", "sum"),
        premium=("premium", "sum"),
        covered=("covered", "sum"),
        changed=("changed_buyer", "nunique"),
    )
    grid = pd.MultiIndex.from_product([products, TIERS], names=["product_id", "tier"])
    summary = summary.reindex(grid, fill_value=0)
    relative = summary[["weighted_delta", "discount", "premium", "covered"]].div(
        summary.volume.clip(lower=1), axis=0
    )
    relative["changed"] = np.log1p(summary.changed)
    observed = (
        (recent.quantity * recent.unit_price)
        .groupby(recent.product_id)
        .sum()
        .reindex(products, fill_value=0)
    )
    return relative.to_numpy().reshape(len(products), -1), observed.to_numpy()


def evaluate(sales_path, reference, output):
    panel = pd.read_csv(reference, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = panel["product"].unique()
    keys = ["product_id", "customer_id", "invoice_no"]
    raw = pd.read_csv(
        sales_path,
        usecols=[*keys, "sale_date", "quantity", "unit_price", "revenue"],
        dtype={name: str for name in keys},
        parse_dates=["sale_date"],
    )
    buyers = (
        raw.dropna(subset=["customer_id"])
        .groupby(["customer_id", "sale_date"], as_index=False)
        .revenue.sum()
    )
    lines = raw[raw.product_id.isin(products)].copy()
    lines["lot"] = np.log2(lines.quantity).astype(int)
    lines["log_price"] = np.log(lines.unit_price)
    data = np.empty((len(panel), 15))
    for name, rows in panel.groupby("month"):
        values, observed = features(lines, buyers, products, pd.Period(name, freq="M"))
        np.testing.assert_allclose(observed, rows.observed, atol=1e-4)
        data[rows.index] = values
    for index, values in enumerate(data.T):
        panel[f"tier_price_{index}"] = values
    panel.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "reference", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
