"""Backtest lagged shared demand factors derived from closed product weeks."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_leading_products import leading_factors
from month_start_calibration import KEYS
from month_start_pooled_mix import load_series
from month_start_returns_mix import predict, select_and_write


def lagged_factors(revenue, day):
    count = min(78, day // 7)
    if count < 16:
        raise ValueError("Expected at least 16 completed weeks")
    boundaries = day - 7 * np.arange(count, -1, -1)
    weeks = np.diff(revenue[:, boundaries], axis=1)
    scale = np.maximum(5, weeks[:, :-1].mean(axis=1, keepdims=True))
    ratios = np.log1p(weeks / scale)
    movement = ratios - ratios.mean(axis=0, keepdims=True)
    return leading_factors(movement.astype(np.float32)).astype(np.float32)


def evaluate(source, sales, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    products = rows["product"].unique()
    if (
        rows.empty
        or rows.duplicated(KEYS).any()
        or not rows.groupby("month").size().eq(len(products)).all()
    ):
        raise ValueError("Expected the same product cohort every month")
    rows["candidate_units"] = rows.hurdle_units
    dates, arrays = load_series(sales, products, enriched=False)

    def features(_arrays, day, _scale):
        return lagged_factors(arrays[0], day)

    rows = predict(
        rows,
        dates,
        arrays,
        None,
        features,
        activity=lambda values: np.abs(values).max(axis=1) >= 0.04,
    )
    select_and_write(rows, output, "factor_units")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
