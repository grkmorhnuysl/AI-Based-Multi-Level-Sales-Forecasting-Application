"""Fit nonnegative forecast combinations using a frozen pre-control window."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linprog
from scipy.sparse import csr_matrix, eye, hstack, vstack


def fit(matrix, truth, target_total=None, total_tolerance=0.025, max_weight=1.25):
    rows, columns = matrix.shape
    matrix = csr_matrix(matrix)
    slack = -eye(rows)
    upper = vstack([hstack([matrix, slack]), hstack([-matrix, slack])])
    limits = np.r_[truth, -truth]
    if target_total is not None:
        total = np.r_[np.asarray(matrix.sum(axis=0)).ravel(), np.zeros(rows)]
        upper = vstack([upper, csr_matrix(total), csr_matrix(-total)])
        limits = np.r_[
            limits,
            target_total * (1 + total_tolerance),
            -target_total * (1 - total_tolerance),
        ]
    result = linprog(
        np.r_[np.zeros(columns), np.ones(rows)],
        A_ub=upper,
        b_ub=limits,
        bounds=[(0, max_weight)] * columns + [(0, None)] * rows,
    )
    if not result.success:
        raise RuntimeError(result.message)
    return result.x[:columns]


def evaluate(base_path, residual_path, segmented=False):
    base = pd.read_csv(base_path, dtype={"product": str})
    residual = pd.read_csv(residual_path, dtype={"product": str})
    columns = ["d2_q0_s0.5_raw", "d2_q0.5_s1_ref", "d3_q0_s1_ref"]
    rows = base.merge(
        residual[["month", "product", *columns]],
        on=["month", "product"],
        validate="one_to_one",
    )
    candidate_columns = ["forecast", "d2_q0.5_alloc", "d4_q0_alloc", *columns]
    rows = rows[rows.month >= "2011-03"].copy()
    matrix = np.maximum(
        0, rows[candidate_columns].to_numpy() - rows.observed.to_numpy()[:, None]
    )
    if segmented:
        level = rows.forecast.to_numpy()
        high_volume = level >= np.quantile(level[rows.month <= "2011-05"], 0.8)
        strong_start = rows.observed.to_numpy() > 0.25 * level
        segment = 2 * high_volume.astype(int) + strong_start.astype(int)
        matrix = np.column_stack(
            [matrix * (segment == key)[:, None] for key in range(4)]
        )
    truth = rows.actual.to_numpy() - rows.observed.to_numpy()
    selection = rows.month <= "2011-05"
    for label, training in [
        ("selection", selection),
        ("historical lower bound", ~selection),
    ]:
        for constrained in (True, False):
            remaining = truth[training].sum() if constrained else None
            weights = fit(matrix[training], truth[training], remaining)
            pred = rows.observed.to_numpy() + matrix @ weights
            print(label, constrained, "weights", weights)
            for mask in (selection, ~selection):
                error = pred[mask] - rows.actual[mask]
                print(
                    "WAPE",
                    100 * error.abs().sum() / rows.actual[mask].sum(),
                    "bias",
                    100 * error.sum() / rows.actual[mask].sum(),
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base_path", type=Path)
    parser.add_argument("residual_path", type=Path)
    parser.add_argument("--segmented", action="store_true")
    evaluate(**vars(parser.parse_args()))
