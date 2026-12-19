"""Backtest comparable transaction-price movements known at month start."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_matched_price import load_prices
from month_start_calibration import KEYS
from month_start_pooled_mix import load_series
from month_start_returns_mix import predict, select_and_write


def price_features(lines, products, cutoff):
    split = cutoff - pd.Timedelta(days=28)
    older = lines.loc[
        lines.sale_date.between(cutoff - pd.Timedelta(days=84), split, inclusive="left")
    ]
    recent = lines.loc[lines.sale_date.between(split, cutoff, inclusive="left")]
    recent_volume = recent.groupby("product_id").quantity.sum().reindex(products, fill_value=0)
    fields = []
    for keys in (["product_id", "lot"], ["product_id", "lot", "customer_id"]):
        reference = older.groupby(keys).log_price.median().rename("older_price")
        matched = recent.join(reference, on=keys, how="inner")
        difference = matched.log_price - matched.older_price
        median = difference.groupby(matched.product_id).median().reindex(products).fillna(0)
        count = matched.groupby("product_id").size().reindex(products, fill_value=0)
        lower = matched.loc[difference.le(-0.05)].groupby("product_id").quantity.sum()
        discount = (lower / recent_volume).reindex(products).fillna(0)
        fields.extend((median, np.log1p(count), discount))
    return np.column_stack(fields).astype(np.float32)


def evaluate(source, sales, output):
    panel = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    products = panel["product"].unique()
    if (
        panel.empty
        or panel.duplicated(KEYS).any()
        or not panel.groupby("month").size().eq(len(products)).all()
    ):
        raise ValueError("Expected matched rows for the same cohort every month")
    panel["candidate_units"] = panel.returns_units
    dates, arrays = load_series(sales, products, enriched=False)
    prices = load_prices(sales, products)

    def features(_arrays, day, _scale):
        return price_features(prices, products, dates[day])

    rows = predict(
        panel,
        dates,
        arrays,
        None,
        features,
        activity=lambda signals: signals[:, 1] > 0,
    )
    select_and_write(rows, output, "price_units")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
