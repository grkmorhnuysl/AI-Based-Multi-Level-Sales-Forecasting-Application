"""Find a hindsight WAPE floor for convex mixtures of saved product forecasts."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from month_start_calibration import KEYS
from month_start_product_mix import SELECTION_END


def read(path, column):
    rows = pd.read_csv(path, usecols=[*KEYS, "actual_units", column], dtype={"product": str})
    if rows.empty or rows.duplicated(KEYS).any():
        raise ValueError("Expected unique product-month forecasts")
    values = rows[["actual_units", column]]
    if not np.isfinite(values).all().all() or values.lt(0).any().any():
        raise ValueError("Expected finite nonnegative revenue amounts")
    return rows.sort_values(KEYS, ignore_index=True)


def error_floor(actual, lower, upper, max_bias=5):
    total = actual.sum()
    if total <= 0:
        raise ValueError("Expected positive actual revenue")
    tolerance = total * max_bias / 100
    if lower.sum() > total + tolerance or upper.sum() < total - tolerance:
        return None
    nearest = np.clip(actual, lower, upper)
    error = nearest - actual
    # Moving away from each row's closest value adds one unit of absolute error per unit moved.
    needed = max(0, abs(error.sum()) - tolerance)
    return {
        "observations": len(actual),
        "rows_where_actual_is_outside_pool": int(np.count_nonzero(error)),
        "unconstrained_wape_percent": float(100 * np.abs(error).sum() / total),
        "wape_floor_with_bias_limit_percent": float(100 * (np.abs(error).sum() + needed) / total),
        "absolute_error_floor_gbp": float((np.abs(error).sum() + needed) / 10_000),
    }


def evaluate(reference, reference_column, candidates):
    rows = read(reference, reference_column)
    budget = rows[reference_column].groupby(rows.month).transform("sum")
    shared = [*KEYS, "actual_units"]
    values = [rows[reference_column].to_numpy()]
    for filename, column in candidates:
        candidate = read(Path(filename), column)
        pd.testing.assert_frame_equal(rows[shared], candidate[shared])
        total = candidate[column].groupby(candidate.month).transform("sum")
        if total.le(0).any():
            raise ValueError(f"Expected positive monthly budget for {column}")
        values.append((candidate[column] * budget / total).to_numpy())
    matrix = np.column_stack(values)
    lower, upper = matrix.min(axis=1), matrix.max(axis=1)
    selection = rows.month.le(SELECTION_END).to_numpy()
    actual = rows.actual_units.to_numpy()
    return {
        "diagnostic_only": True,
        "forecasts_in_pool": matrix.shape[1],
        "selection": error_floor(actual[selection], lower[selection], upper[selection]),
        "historical": error_floor(actual[~selection], lower[~selection], upper[~selection]),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("reference_column")
    parser.add_argument("--candidates", nargs=2, action="append", required=True)
    print(json.dumps(evaluate(**vars(parser.parse_args())), indent=2))
