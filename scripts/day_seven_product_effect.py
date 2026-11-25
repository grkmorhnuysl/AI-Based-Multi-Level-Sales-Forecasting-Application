"""Estimate persistent product effects from closed-month forecast residuals."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def effect(residuals, sizes, half_life, shrinkage):
    age = np.arange(len(sizes) - 1, -1, -1)[:, None]
    weight = 0.5 ** (age / half_life)
    exposure = (sizes * weight).sum(axis=0)
    error = (residuals * weight).sum(axis=0)
    pooled = error.sum() / exposure.sum()
    return (error + shrinkage * pooled) / (exposure + shrinkage), pooled


def evaluate(source, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    rows = rows.loc[rows.month.ge("2011-03")].reset_index(drop=True)
    base = "d4_q0_alloc"
    anchors = ["fixed_False", "rolling_True"]
    predictions = {}
    residuals, sizes = [], []
    months = rows.month.unique()
    for month, group in rows.groupby("month"):
        observed = group.observed.to_numpy()
        actual = group.actual.to_numpy() - observed
        identity = group[base].to_numpy() - observed
        size = np.maximum(30, identity)
        if list(months).index(month) >= 3:
            for anchor in anchors:
                target = group[anchor].to_numpy() - observed
                for half_life in (2, 6):
                    for shrinkage in (300, 1200):
                        relative, pooled = effect(
                            np.asarray(residuals),
                            np.asarray(sizes),
                            half_life,
                            shrinkage,
                        )
                        # Keep the aggregate scale of each independently fitted anchor.
                        scale = target.sum()
                        for strength in (0.5, 1):
                            estimate = np.maximum(
                                0, target + size * (relative - pooled) * strength
                            )
                            value = estimate * scale / estimate.sum()
                            name = f"{anchor}_h{half_life}_s{shrinkage}_w{strength}"
                            predictions.setdefault(name, np.full(len(rows), np.nan))[
                                group.index
                            ] = observed + value
        residuals.append(actual - identity)
        sizes.append(size)
    control = rows.month.gt("2011-05")
    for name, pred in predictions.items():
        rows[name] = pred
        error = (pred - rows.actual)[control]
        total = rows.loc[control, "actual"].sum()
        print(
            name,
            "WAPE",
            100 * error.abs().sum() / total,
            "bias",
            100 * error.sum() / total,
        )
    rows.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    evaluate(**vars(parser.parse_args()))
