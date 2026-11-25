"""Bound the gain available from existing day-seven candidates by forecast group."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_model_combination import fit


def evaluate(directory):
    path = directory / "rolling-day-seven-blend-peer.csv"
    scores = pd.read_csv(path, dtype={"product": str})
    network = pd.read_csv(
        directory / "day-seven-shallow-network.csv", dtype={"product": str}
    )
    new = ["p0.5_allocated", "p0.5_blend", "p2_allocated"]
    keys = ["month", "product"]
    scores = scores.merge(network[keys + new], on=keys, validate="one_to_one")
    candidates = [
        name
        for name in scores
        if name in ("forecast", "d4_q0_alloc", *new)
        or ".csv" in name
        or name.startswith(
            (
                "catalog-peer-",
                "new-buyer-",
                "remaining-revenue-",
                "invoice-graph-",
                "large-invoice-",
                "invoice-frequency-",
                "channel-",
            )
        )
    ]
    estimated = scores[candidates].to_numpy()
    if not np.isfinite(estimated).all():
        raise ValueError("Incomplete forecast candidate matrix")
    actual = scores.actual.to_numpy()
    observed = scores.observed.to_numpy()
    selection = scores.month.le("2011-05").to_numpy()
    control = ~selection
    if control.sum() != 14418:
        raise ValueError("Expected original six-month control cohort")
    remaining = np.maximum(0, estimated - observed[:, None])
    target = actual - observed
    threshold = scores.loc[selection, "forecast"].quantile(0.8)
    group = np.where(observed <= 0, 0, np.where(scores.forecast >= threshold, 2, 1))
    segmented = np.column_stack(
        [remaining * (group == segment)[:, None] for segment in range(3)]
    )
    print(len(candidates), "candidates, cutoff for high volume", threshold, flush=True)
    for partition, training in (("selection", selection), ("retrospective", control)):
        for limited in (False, True):
            total = target[training].sum()
            tolerance = 0.05 * actual[training].sum() / total
            weights = fit(
                segmented[training],
                target[training],
                total if limited else None,
                total_tolerance=tolerance,
            )
            for label, test in (("selection", selection), ("control", control)):
                error = observed[test] + segmented[test] @ weights - actual[test]
                print(
                    partition,
                    limited,
                    label,
                    "WAPE",
                    100 * abs(error).sum() / actual[test].sum(),
                    "bias",
                    100 * error.sum() / actual[test].sum(),
                    flush=True,
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    evaluate(**vars(parser.parse_args()))
