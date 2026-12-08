"""Walk forward through closed months to calibrate remaining revenue by group."""

import argparse
from itertools import product

import numpy as np
import pandas as pd
from verify_day_seven_target import KEYS, read_panel


def run(source, output):
    panel = read_panel(source, "forecast")
    segments = pd.read_csv(source, dtype={"product": str}, usecols=KEYS + ["segment"])
    panel = panel.merge(segments, on=KEYS, validate="one_to_one")
    panel["segment"] = panel.segment.fillna("active")
    grid = (1, 0.9, 1.1, 0.75, 1.25, 1.5)
    pairs = list(product(grid, repeat=2))
    losses = np.zeros(len(pairs))
    oracle = 0.0
    for month, rows in panel.groupby("month", sort=True):
        remaining = (rows.forecast - rows.observed).to_numpy()
        target = (rows.actual - rows.observed).to_numpy()
        choice = int(losses.argmin())
        pooled = min((i for i, (a, b) in enumerate(pairs) if a == b), key=losses.__getitem__)
        for i, (regular, sparse) in enumerate(pairs):
            factor = rows.segment.map({"active": 1, "regular": regular, "sparse": sparse})
            adjusted = remaining * factor.to_numpy()
            adjusted *= remaining.sum() / adjusted.sum()
            if i == pooled:
                panel.loc[rows.index, "pooled"] = rows.observed + adjusted
            if i == choice:
                panel.loc[rows.index, "selected"] = rows.observed + adjusted
                print(month, regular, sparse, round(abs(remaining-target).sum()-abs(adjusted-target).sum(), 2))
            losses[i] += abs(adjusted - target).sum()
        # Optimistic bound: give each group its own hindsight multiplier,
        # even relaxing total conservation and the grid.
        for indices in rows.groupby("segment").indices.values():
            r, y = remaining[indices], target[indices]
            positive = r > 0
            ratio = y[positive] / r[positive]
            order = ratio.argsort()
            weights = r[positive][order].cumsum()
            k = ratio[order][weights.searchsorted(weights[-1] / 2)] if len(weights) else 1
            oracle += abs(k*r-y).sum()
    np.testing.assert_allclose(panel.groupby("month").selected.sum(), panel.groupby("month").forecast.sum())
    print("Unconstrained hindsight WAPE", 100 * oracle / panel.actual.sum())
    panel.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("output")
    run(**vars(parser.parse_args()))
