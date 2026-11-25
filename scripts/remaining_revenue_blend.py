"""Backtest robust revenue blends with weights fitted before the historical control."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linprog
from scipy.sparse import csr_matrix, eye, hstack, vstack


def fit(features, actual):
    sample_count, feature_count = features.shape
    matrix = csr_matrix(features)
    slack = -eye(sample_count)
    result = linprog(
        np.r_[np.zeros(feature_count), np.ones(sample_count)],
        A_ub=vstack([hstack([matrix, slack]), hstack([-matrix, slack])]),
        b_ub=np.r_[actual, -actual],
        bounds=[(0, 1.25)] * feature_count + [(0, None)] * sample_count,
    )
    if not result.success:
        raise ValueError(result.message)
    return result.x[:feature_count]


def evaluate(source):
    rows = pd.read_csv(source)
    columns = ["forecast", "pace", "recent", "weekly_0.5", "weekly_0.65", "weekly_0"]
    features = np.maximum(
        0, rows[columns].to_numpy() - rows.observed.to_numpy()[:, None]
    )
    actual = rows.actual - rows.observed
    selection = rows.month <= "2011-05"
    # Separate low and high starts based on observed versus expected early sales.
    pace = rows.pace / rows.forecast.replace(0, np.nan)
    segments = [
        np.ones(len(rows), dtype=bool),
        pace.fillna(0).to_numpy() < 0.65,
        pace.fillna(0).to_numpy() > 1.35,
    ]
    for segment_masks in (
        [segments[0]],
        [segments[1], ~(segments[1] | segments[2]), segments[2]],
    ):
        forecast = rows.observed.to_numpy().copy()
        for segment in segment_masks:
            mask = selection & segment
            weights = fit(features[mask], actual[mask])
            forecast[segment] += features[segment] @ weights
            print("weights", weights)
        for mask in (selection, ~selection):
            error = forecast[mask] - rows.actual[mask]
            print(
                "WAPE",
                100 * abs(error).sum() / rows.actual[mask].sum(),
                "bias",
                100 * error.sum() / rows.actual[mask].sum(),
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    evaluate(parser.parse_args().source)
