"""Matched metrics and paired product-path bootstrap for the expanding catalog."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from astra_catalog import YEARS
from astra_compare import segments
from astra_report import metrics

NAMES = ("seasonal", "fallback", "transfer", "life")


def masks(d):
    return {
        "known": np.ones(len(d["ids"]), bool),
        "core": d["core"],
        "added": ~d["core"],
        "recent": d["recent"],
        "older_added": ~d["core"] & ~d["recent"],
    }


def bootstrap(data, group, names):
    ids = np.unique(np.concatenate([d["ids"][masks(d)[group]] for d in data]))
    values = np.zeros((len(data), len(names) + 1, len(ids)))
    for i, d in enumerate(data):
        m = masks(d)[group]
        loc = np.searchsorted(ids, d["ids"][m])
        y = d["actual"][m]
        values[i, 0, loc] = y.sum(1)
        for j, key in enumerate(names, 1):
            values[i, j, loc] = abs(d[key][m] - y).sum(1)
    rng = np.random.default_rng(42)
    samples = []
    for _ in range(20):
        w = rng.multinomial(len(ids), np.full(len(ids), 1 / len(ids)), size=100)
        sums = values @ w.T
        samples.append((100 * (sums[:, 1:] - sums[:, 1:2]) / sums[:, :1]).mean(0))
    return np.quantile(np.concatenate(samples, axis=1), [0.025, 0.975], axis=1)


def report(root, names=NAMES):
    data = []
    rows = []
    products = []
    for year in YEARS:
        with np.load(root / f"{year}.npz") as f:
            d = dict(f)
        data.append(d)
        total = d["actual"].sum() + d["unknown"]
        print(year, len(d["ids"]), d["launches"], d["unknown"], d["seconds"])
        for group, mask in masks(d).items():
            y = d["actual"][mask]
            past = d["past"][mask]
            groups = segments(past[:, -12:], True)
            diff = past[:, 12:] - past[:, :-12]
            count = np.maximum(1, np.isfinite(diff).sum(1))
            scale = np.nansum(abs(diff), 1) / count
            sq = np.nansum(diff**2, 1) / count
            valid = scale > 0
            for key in names:
                p = d[key][mask]
                err = p - y
                row = {
                    "year": year,
                    "group": group,
                    "model": key,
                    "reference": names[0],
                    "share": 100 * y.sum() / total,
                    "sales": y.sum(),
                    "items": len(y),
                    **metrics(y, p),
                    "scaled_n": valid.sum(),
                    "mase": (abs(err[valid]).mean(1) / scale[valid]).mean(),
                    "rmsse": np.sqrt((err[valid] ** 2).mean(1) / sq[valid]).mean(),
                }
                for k, m in groups.items():
                    row[k] = abs(err[m]).sum()
                for k, sl in [
                    ("h13", slice(0, 3)),
                    ("h46", slice(3, 6)),
                    ("h712", slice(6, 12)),
                ]:
                    row[k] = metrics(y[:, sl], p[:, sl])["wape"]
                if group == "known":
                    row["zero_launch_wape"] = (
                        100 * (abs(err).sum() + d["unknown"]) / total
                    )
                    row["zero_launch_bias"] = 100 * (err.sum() - d["unknown"]) / total
                    products.append(
                        pd.DataFrame(
                            {
                                "year": year,
                                "model": key,
                                "reference": names[0],
                                "id": d["ids"],
                                "core": d["core"],
                                "recent": d["recent"],
                                "sales": y.sum(1),
                                "ae": abs(err).sum(1),
                                "se": (err**2).sum(1),
                                "signed": err.sum(1),
                            }
                        )
                    )
                rows.append(row)
    frame = pd.DataFrame(rows)
    frame.to_csv(root / "origins.csv", index=False)
    pd.concat(products).to_csv(root / "products.csv", index=False)
    board = []
    for group, tab in frame.groupby("group"):
        intervals = bootstrap(data, group, names)
        base = tab[tab.model == names[0]]
        y = np.concatenate([d["actual"][masks(d)[group]] for d in data])
        for j, key in enumerate(names):
            sub = tab[tab.model == key]
            p = np.concatenate([d[key][masks(d)[group]] for d in data])
            score = metrics(y, p)
            row = {
                "group": group,
                "model": key,
                "reference": names[0],
                "avg": sub.wape.mean(),
                "sd": sub.wape.std(ddof=0),
                "worst": sub.wape.max(),
                "passes": (sub.wape <= 30).sum(),
                **score,
                "gain": 100 * (1 - score["mae"] / (base.mae @ base.n / base.n.sum())),
                "rmse_diff": score["rmse"]
                - np.sqrt(base.rmse**2 @ base.n / base.n.sum()),
                "low": intervals[0, j],
                "high_ci": intervals[1, j],
            }
            for seg in ("high", "sparse"):
                row[seg] = (
                    100 * (sub[seg].sum() / base[seg].sum() - 1)
                    if base[seg].sum()
                    else np.nan
                )
            row["pass_numeric"] = bool(
                row["avg"] <= 30
                and abs(row["bias"]) <= 10
                and row["passes"] == 3
                and row["gain"] >= 5
                and row["rmse_diff"] <= 0
                and row["high"] <= 5
                and row["sparse"] <= 10
            )
            board.append(row)
    result = pd.DataFrame(board)
    result.to_csv(root / "board.csv", index=False)
    print(result[result.group != "core"].round(2).to_string(index=False))
    print(
        frame[(frame.model == names[-1]) & (frame.group == "known")]
        .round(3)
        .to_string(index=False)
    )


if __name__ == "__main__":
    report(Path(sys.argv[1]))
