"""Measure what aligned forecast combinations can achieve with existing signals."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linprog
from scipy.sparse import csc_matrix, eye, hstack, vstack
from verify_day_seven_target import KEYS, read_panel


def fit(matrix, actual, groups, anchor_share, bias_limit):
    count, width = matrix.shape
    group_mask = groups[:, None] == np.arange(3)
    design = csc_matrix((matrix[:, None, :] * group_mask[:, :, None]).reshape(count, -1))
    identity = eye(count, format="csc")
    inequalities = vstack([hstack([design, -identity]), hstack([-design, -identity])])
    bounds = np.r_[actual, -actual]
    if bias_limit is not None:
        total = np.asarray(design.sum(axis=0))
        totals = hstack([csc_matrix(np.vstack([total, -total])), csc_matrix((2, count))])
        inequalities = vstack([inequalities, totals])
        bounds = np.r_[bounds, actual.sum() * (1 + bias_limit), -actual.sum() * (1 - bias_limit)]
    equality = hstack([csc_matrix(np.repeat(np.eye(3), width, axis=1)), csc_matrix((3, count))])
    weight_bounds = [(anchor_share if j % width == 0 else 0, 1) for j in range(3 * width)]
    result = linprog(
        np.r_[np.zeros(3 * width), np.ones(count)],
        A_ub=inequalities, b_ub=bounds, A_eq=equality, b_eq=np.ones(3),
        bounds=weight_bounds + [(0, None)] * count, method="highs",
    )
    if not result.success:
        raise ValueError(result.message)
    return result.x[:3 * width].reshape(3, width)


def run(reference, directory, output):
    panel = read_panel(reference, "pooled")
    keys = panel[KEYS + ["observed", "actual"]]
    predictions = {"pooled": panel.pooled.to_numpy()}
    paths = sorted(set(directory.glob("day-seven-*-increment.csv"))
                   | set(directory.glob("day-seven-*-calibrated.csv")))
    for path in paths:
        try:
            candidate = read_panel(path, "forecast")
            pd.testing.assert_frame_equal(candidate[keys.columns], keys, check_exact=False)
        except (ValueError, AssertionError) as exc:
            print("Excluded", path.name, str(exc).splitlines()[0])
            continue
        predictions[path.stem] = candidate.forecast.to_numpy()
    matrix = np.unique(np.column_stack(list(predictions.values())), axis=1, return_index=True)[1]
    matrix = np.column_stack(list(predictions.values()))[:, np.sort(matrix)]
    actual = panel.actual.to_numpy()
    months = panel.month.to_numpy()
    rank = (panel.pooled - panel.observed).groupby(panel.month).rank(method="first", ascending=False)
    groups = np.select([panel.observed.eq(0), rank.le(481)], [0, 1], default=2)
    print("Distinct forecasts", matrix.shape[1], flush=True)
    fitted = fit(matrix, actual, groups, 0, 0.05)
    oracle = (matrix * fitted[groups]).sum(axis=1)
    print("Hindsight WAPE", 100 * np.abs(oracle - actual).sum() / actual.sum(), flush=True)
    panel["forecast"] = panel.pooled
    for month in sorted(set(months))[2:]:
        past, current = months < month, months == month
        weights = fit(matrix[past], actual[past], groups[past], 0.75, None)
        values = (matrix[current] * weights[groups[current]]).sum(axis=1)
        observed = panel.loc[current, "observed"].to_numpy()
        remaining = values - observed
        budget = (panel.loc[current, "pooled"] - observed).sum()
        panel.loc[current, "forecast"] = observed + remaining * budget / remaining.sum()
        print(month, flush=True)
    panel.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("reference", "directory", "output"):
        parser.add_argument(arg, type=Path)
    run(**vars(parser.parse_args()))
