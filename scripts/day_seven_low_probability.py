"""Use sale probabilities to limit overprediction of products likely to stay inactive."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def adjust(frame, original, threshold, strength):
    known = frame.observed.to_numpy()
    remainder = frame[original].to_numpy() - known
    probability = frame.sale_probability.to_numpy()
    factor = 1 - strength * np.maximum(0, 1 - probability / threshold)
    reduced = remainder * factor
    codes = pd.factorize(frame.month)[0]
    old = np.bincount(codes, weights=remainder)
    new = np.bincount(codes, weights=reduced)
    return known + reduced * (old / new)[codes]


def evaluate(source, anchor, output):
    rows = pd.read_csv(source, dtype={"product": str})
    before = rows[rows.month.le("2011-05")]
    settings = [(t, s) for t in (0.05, 0.10, 0.20, 0.35, 0.5) for s in (0, 0.5, 1)]
    chosen = min(
        settings,
        key=lambda item: abs(
            adjust(before, "d4_q0_alloc", *item) - before.actual
        ).sum(),
    )
    base = pd.read_csv(anchor, dtype={"product": str}).rename(
        columns={"forecast": "original"}
    )
    keys = ["month", "product"]
    panel = rows[rows.month.gt("2011-05")].merge(
        base[keys + ["original"]], on=keys, validate="one_to_one"
    )
    panel["forecast"] = adjust(panel, "original", *chosen)
    panel.to_csv(output, index=False, mode="x")
    print("selected", chosen)
    for name in ("original", "forecast"):
        error = panel[name] - panel.actual
        print(
            name,
            "WAPE",
            100 * error.abs().sum() / panel.actual.sum(),
            "bias",
            100 * error.sum() / panel.actual.sum(),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "anchor", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
