"""Verify the historical month-start WAPE milestone on matched GBP product rows."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from month_start_calibration import KEYS
from month_start_product_mix import SELECTION_END

START = "2011-06"
END = "2011-11"
PRODUCTS = 2403


def read_control(path, forecast):
    rows = pd.read_csv(path, dtype={"month": str, "product": str})
    rows = rows.loc[rows.month.gt(SELECTION_END)].sort_values(KEYS, ignore_index=True)
    expected = pd.period_range(START, END, freq="M").astype(str).tolist()
    if (
        rows.month.unique().tolist() != expected
        or not rows.groupby("month").size().eq(PRODUCTS).all()
    ):
        raise ValueError("Expected all six historical months with 2,403 products each")
    if rows[KEYS].isna().any().any() or rows.duplicated(KEYS).any():
        raise ValueError("Expected unique product-month rows")
    columns = ["actual_units", forecast]
    if not np.isfinite(rows[columns]).all().all() or rows[columns].lt(0).any().any():
        raise ValueError("Expected finite nonnegative actual and forecast amounts")
    return rows[[*KEYS, *columns]]


def verify(reference, candidate, column, improvement=3.0, max_wape=30.0, max_bias=5.0):
    before = read_control(reference, "forecast_units")
    after = read_control(candidate, column)
    pd.testing.assert_frame_equal(before[[*KEYS, "actual_units"]], after[[*KEYS, "actual_units"]])
    actual = before.actual_units
    total = actual.sum()
    if total <= 0:
        raise ValueError("Expected positive actual revenue for WAPE")
    baseline = before.forecast_units - actual
    error = after[column] - actual
    wape = float(100 * error.abs().sum() / total)
    bias = float(100 * error.sum() / total)
    reference_wape = float(100 * baseline.abs().sum() / total)
    gain = reference_wape - wape
    return {
        "evidence": "previously reviewed historical control",
        "observations": len(after),
        "reference_wape_percent": reference_wape,
        "wape_percent": wape,
        "bias_percent": bias,
        "wape_improvement_points": gain,
        "absolute_error_saved_gbp": float((baseline.abs().sum() - error.abs().sum()) / 10_000),
        "improved_months": int(
            (baseline.abs() - error.abs()).groupby(after.month).sum().gt(0).sum()
        ),
        "meets_historical_milestone": gain >= improvement and abs(bias) <= max_bias,
        "meets_historical_target": wape <= max_wape and abs(bias) <= max_bias,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("column")
    parser.add_argument("--improvement", type=float, default=3.0)
    parser.add_argument("--max-wape", type=float, default=30.0)
    parser.add_argument("--max-bias", type=float, default=5.0)
    report = verify(**vars(parser.parse_args()))
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["meets_historical_milestone"] else 1)
