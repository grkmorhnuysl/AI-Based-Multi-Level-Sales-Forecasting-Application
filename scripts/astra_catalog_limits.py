"""Post-score diagnostics. Never imported into any feature or forecast path."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from astra_catalog import YEARS
from astra_catalog_report import masks


def best_factor(y, p):
    ratio = np.divide(y, p, out=np.zeros_like(y, dtype=float), where=p > 0)
    order = ratio.argsort(axis=1)
    weights = np.take_along_axis(p, order, axis=1)
    rank = (weights.cumsum(1) >= p.sum(1, keepdims=True) / 2).argmax(1)
    return np.take_along_axis(ratio, order, axis=1)[np.arange(len(p)), rank, None]


def diagnose(y, p):
    forecast = p.sum(1, keepdims=True)
    actual = y.sum(1, keepdims=True)
    perfect_total = p * np.divide(
        actual, forecast, out=np.zeros_like(actual), where=forecast > 0
    )
    perfect_scale = p * best_factor(y, p)

    def loss(m):
        return 100 * abs(m - y).sum() / actual.sum()

    return {
        "wape": loss(p),
        "exact_annual_same_shape": loss(perfect_total),
        "best_scalar": loss(perfect_scale),
        "annual_error_only": 100 * abs(forecast - actual).sum() / actual.sum(),
        "zero_actual_error_share": 100 * p[y == 0].sum() / abs(p - y).sum(),
    }


def run(root):
    rows = []
    for year in YEARS:
        with np.load(root / f"{year}.npz") as f:
            groups = masks(f)
            y = f["actual"]
            for key in ("life", "repeat", "mean", "blend"):
                p = f[key]
                remaining = (
                    0.3 * y.sum() - abs(y[groups["core"]] - p[groups["core"]]).sum()
                )
                for group, m in groups.items():
                    rows.append(
                        {
                            "year": year,
                            "group": group,
                            "model": key,
                            **diagnose(y[m], p[m]),
                            "added_max": 100 * remaining / y[groups["added"]].sum(),
                        }
                    )
    pd.DataFrame(rows).to_csv(root / "limits.csv", index=False)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
