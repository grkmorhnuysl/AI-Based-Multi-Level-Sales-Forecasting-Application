"""IA-OOF-02. Only fully closed prior annual forecasts enter the archive."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from astra_compare import segments
from astra_report import metrics


def predict(archive, current):
    # With monthly origins, first forecast covers 12 dates. Each subsequent
    # closed path contributes only its last (previously unseen) date.
    def history(key):
        return np.column_stack([archive[0][key], *[d[key][:, -1] for d in archive[1:]]])

    y = history("actual")
    a = history("store50")
    b = history("seasonal")
    delta = a - b
    xy = ((y - b) * delta).sum(1)
    xx = (delta**2).sum(1)
    global_weight = np.clip(xy.sum() / xx.sum(), 0, 1) if xx.sum() else 0.5
    local = np.divide(xy, xx, out=np.full_like(xy, global_weight), where=xx > 0)
    weight = (np.clip(local, 0, 1) * y.shape[1] + 12 * global_weight) / (
        y.shape[1] + 12
    )
    base = current["seasonal"]
    change = current["store50"] - base
    models = {
        "global": base + global_weight * change,
        "local": base + weight[:, None] * change,
    }

    # Each closed origin contributes to its own horizon band for coverage.
    def scale(d):
        return np.maximum(1, d["past"][:, -12:].mean(1))

    def group(d):
        m = segments(d["past"][:, -12:], True)
        return np.where(m["high"], 2, m["sparse"].astype(int))

    radius = np.empty_like(base)
    for sl in [slice(0, 3), slice(3, 6), slice(6, 12)]:
        for k in range(3):
            residual = []
            for d in archive:
                mask = group(d) == k
                residual.append(
                    (
                        abs(d["actual"][mask, sl] - d["store50"][mask, sl])
                        / scale(d)[mask, None]
                    ).ravel()
                )
            mask = group(current) == k
            radius[mask, sl] = scale(current)[mask, None] * np.quantile(
                np.concatenate(residual), 0.8
            )
    return (
        models,
        np.maximum(0, current["store50"] - radius),
        current["store50"] + radius,
    )


def run(root):
    meta = json.loads((root / "manifest.json").read_text())
    paths = []
    rows = []
    for i, start in enumerate(meta["validation"]):
        with np.load(root / f"{start}.npz") as f:
            paths.append(dict(f))
        if i < 12:
            continue
        d = paths[i]
        pred, lo, hi = predict(paths[: i - 11], d)
        y = d["actual"]
        for key in ["seasonal", "store50"]:
            pred[key] = d[key]
        for name, p in pred.items():
            row = {
                "start": start,
                "model": name,
                **metrics(y, p),
                "coverage": np.mean((y >= lo) & (y <= hi)),
                "width": np.mean(hi - lo),
            }
            for k, mask in segments(d["past"][:, -12:], True).items():
                row[k] = abs(p[mask] - y[mask]).sum()
            rows.append(row)
    tab = pd.DataFrame(rows)
    tab.to_csv(root / "oof.csv", index=False)
    tab["mse"] = tab.rmse**2
    report = tab.groupby("model").mean(numeric_only=True)
    report["rmse"] = np.sqrt(report.pop("mse"))
    print(report.round(3).to_string())
    print(tab.groupby("model").wape.max())


if __name__ == "__main__":
    run(Path(sys.argv[1]))
