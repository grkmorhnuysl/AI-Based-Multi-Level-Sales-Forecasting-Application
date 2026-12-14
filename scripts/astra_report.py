"""Offline scoring only. Oracle diagnostics never feed back to forecasting."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

MODELS = ["middle", "promo", "seasonal", "local50", "peer50", "peer55", "direct"]


def metrics(y, p):
    ok = np.isfinite(y)
    d = (p - y)[ok]
    total = y[ok].sum()
    return {
        "n": len(d),
        "wape": 100 * abs(d).sum() / total if total else np.nan,
        "bias": 100 * d.sum() / total if total else np.nan,
        "mae": abs(d).mean() if len(d) else np.nan,
        "rmse": np.sqrt(np.mean(d * d)) if len(d) else np.nan,
        "median": np.median(d) if len(d) else np.nan,
    }


def summarize(dest):
    config = json.loads((dest / "manifest.json").read_text())
    rows, diagnostics, products, segments = [], [], [], []
    paths, actuals = [], []
    for start in config["validation"]:
        with np.load(dest / f"{start}.npz") as stream:
            d = dict(stream)
        y = d["actual"]
        actuals.append(y)
        ok = np.isfinite(y)
        eligible = ok & (d["threshold"] > 0)
        spike = y > d["threshold"]
        campaign = (d["marked"] >= 0.25 * y) & (y > 0)
        covered = (d["lower"] <= y) & (d["upper"] >= y)
        oracle_campaign = d["scale"] * d["campaign"][campaign.astype(int)]
        oracle_event = np.where(
            eligible, d["scale"] * d["event"][spike.astype(int)], d["middle"]
        )
        diagnostics.append(
            {
                "start": start,
                "seconds": float(d["seconds"]),
                "coverage": covered[ok].mean(),
                "width": (d["upper"] - d["lower"])[ok].mean(),
                "brier": np.mean((d["prob"][eligible] - spike[eligible]) ** 2),
                "constant": np.mean((d["prior"] - spike[eligible]) ** 2),
                "campaign": metrics(y, oracle_campaign)["wape"],
                "event": metrics(y, oracle_event)["wape"],
            }
        )
        h = d["h"]
        rank = np.argsort(-np.nansum(h, axis=1), kind="stable").argsort()
        sparse = ((h == 0).sum(1) * 2 >= np.isfinite(h).sum(1)) & np.isfinite(h).any(1)
        months = np.arange(12)
        groups = {"high": rank < 39, "sparse": sparse, "without10": rank >= 10}
        masks = {k: v[:, None] for k, v in groups.items()}
        masks.update(
            h13=months < 3,
            h46=(months >= 3) & (months < 6),
            h712=months >= 6,
            spikes=eligible & spike,
            ordinary=eligible & ~spike,
        )
        diff = d["past"][:, 12:] - d["past"][:, :-12]
        n = np.isfinite(diff).sum(1)
        a = np.nansum(abs(diff), axis=1) / np.maximum(1, n)
        b = np.nansum(diff**2, axis=1) / np.maximum(1, n)
        paths.append(np.stack([d[m] for m in MODELS]))
        for name in MODELS:
            p = d[name]
            err = p - y
            valid = (a > 0) & ok.any(1)
            count = ok.sum(1)
            ae = np.nansum(abs(err), axis=1)
            se = np.nansum(err**2, axis=1)
            rows.append(
                dict(
                    start=start,
                    model=name,
                    group=str(d["group"]),
                    **metrics(y, p),
                    months=ok.any(0).sum(),
                    scaled_n=int(valid.sum()),
                    mase=np.mean(ae[valid] / count[valid] / a[valid]),
                    rmsse=np.mean(np.sqrt(se[valid] / count[valid] / b[valid])),
                )
            )
            for key, mask in masks.items():
                segments.append(
                    dict(
                        start=start,
                        model=name,
                        segment=key,
                        **metrics(np.where(mask, y, np.nan), p),
                    )
                )
            products.append(
                pd.DataFrame(
                    {
                        "start": start,
                        "model": name,
                        "index": np.arange(len(y)),
                        "n": count,
                        "actual": np.nansum(y, axis=1),
                        "absolute": ae,
                        "squared": se,
                        "signed": np.nansum(err, axis=1),
                    }
                )
            )
    tab = pd.DataFrame(rows)
    tab.to_csv(dest / "origins.csv", index=False)
    pd.concat(products).to_csv(dest / "products.csv", index=False)
    pd.DataFrame(segments).to_csv(dest / "segments.csv", index=False)
    diag = pd.DataFrame(diagnostics)
    diag.to_csv(dest / "diagnostics.csv", index=False)
    print(diag.mean(numeric_only=True), "total seconds", diag.seconds.sum())
    y = np.stack(actuals)
    preds = np.stack(paths, axis=1)
    weights = (
        np.random.default_rng(42).multinomial(194, np.ones(194) / 194, size=2000).T
    )
    denom = np.nansum(y, axis=2) @ weights
    ref = metrics(y, preds[0])
    summary = []
    for name, p in zip(MODELS, preds, strict=True):
        sub = tab[tab.model == name]
        out = metrics(y, p)
        delta = np.nansum(abs(p - y) - abs(preds[0] - y), axis=2)
        boot = (100 * (delta @ weights) / denom).mean(0)
        summary.append(
            dict(
                model=name,
                **out,
                mean=sub.wape.mean(),
                sd=sub.wape.std(ddof=0),
                worst=sub.wape.max(),
                worst_start=sub.loc[sub.wape.idxmax(), "start"],
                bias_mean=sub.bias.mean(),
                passes=(sub.wape <= 30).sum(),
                joint=((sub.wape <= 30) & (sub.bias.abs() <= 10)).sum(),
                complete=sub[sub.months == 12].wape.mean(),
                early=sub[sub.group == "early"].wape.mean(),
                late=sub[sub.group == "late"].wape.mean(),
                mase=sub.mase.mean(),
                rmsse=sub.rmsse.mean(),
                gain=100 * (1 - out["mae"] / ref["mae"]),
                rmse_diff=out["rmse"] - ref["rmse"],
                low=np.quantile(boot, 0.025),
                high=np.quantile(boot, 0.975),
            )
        )
    board = pd.DataFrame(summary)
    board.to_csv(dest / "summary.csv", index=False)
    print(board.round(3).to_string(index=False))


if __name__ == "__main__":
    summarize(Path(sys.argv[1]))
