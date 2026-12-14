"""Matched path comparison for IA-REV-01 and CER-MIX-02."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from astra_report import metrics


def segments(h, iowa):
    n = len(h)
    ranks = np.argsort(-np.nansum(h, 1), kind="stable").argsort()
    seen = np.isfinite(h).sum(1)
    sparse = ((h <= 0).sum(1) * 2 >= seen) & (seen > 0)
    return {
        "high": ranks < np.ceil(0.2 * n),
        "sparse": sparse,
        "without10": ranks >= 10,
    }


def compare(out):
    meta = json.loads((out / "manifest.json").read_text())
    ia = meta["id"] == "IA-REV-01"
    names = (
        ["seasonal", "median", "trend", "cash50", "store50", "tweedie", "blend"]
        if ia
        else ["middle", "peer55", "fixed", "dynamic"]
    )
    data = []
    rows = []
    costs = []
    products = []
    for start in meta["validation"]:
        with np.load(out / f"{start}.npz") as stream:
            d = dict(stream)
        if not ia:
            with np.load(out.parent / meta["parent"] / f"{start}.npz") as stream:
                d.update(dict(stream))
        else:
            for key, (fit, pred) in json.loads(str(d["timing"])).items():
                costs.append([start, key, fit, pred])
        y = d["actual"]
        past = d["past"]
        masks = segments(past[:, -12:] if ia else d["h"], ia)
        diff = past[:, 12:] - past[:, :-12]
        scale = np.nansum(abs(diff), 1) / np.maximum(1, np.isfinite(diff).sum(1))
        square = np.nansum(diff**2, 1) / np.maximum(1, np.isfinite(diff).sum(1))
        count = np.isfinite(y).sum(1)
        use = (scale > 0) & (count > 0)
        for name in names:
            p = d[name]
            if not np.isfinite(p).all() or p.shape != y.shape:
                raise ValueError("Prediction coverage")
            error = p - y
            ae = np.nansum(abs(error), 1)
            se = np.nansum(error**2, 1)
            row = {
                "start": start,
                "model": name,
                **metrics(y, p),
                "scaled_n": use.sum(),
                "mase": (ae[use] / count[use] / scale[use]).mean(),
                "rmsse": np.sqrt(se[use] / count[use] / square[use]).mean(),
            }
            for key, mask in masks.items():
                row[key + "_n"] = count[mask].sum()
                row[key + "_ae"] = ae[mask].sum()
                row[key] = metrics(y[mask], p[mask])["wape"]
            for key, sl in [
                ("h13", slice(0, 3)),
                ("h46", slice(3, 6)),
                ("h712", slice(6, 12)),
            ]:
                row[key] = metrics(y[:, sl], p[:, sl])["wape"]
            rows.append(row)
            products.append(
                pd.DataFrame(
                    {
                        "start": start,
                        "model": name,
                        "index": np.arange(len(y)),
                        "n": count,
                        "actual": np.nansum(y, 1),
                        "absolute": ae,
                        "squared": se,
                        "signed": np.nansum(error, 1),
                    }
                )
            )
        data.append(np.stack([y, *[d[k] for k in names]]))
    tab = pd.DataFrame(rows)
    tab.to_csv(out / "metrics.csv", index=False)
    pd.concat(products).to_csv(out / "products.csv", index=False)
    if costs:
        pd.DataFrame(costs, columns=["start", "model", "fit", "predict"]).to_csv(
            out / "costs.csv", index=False
        )
    y, *models = np.stack(data, axis=1)
    n = y.shape[1]
    weights = np.random.default_rng(42).multinomial(n, np.ones(n) / n, size=2000).T
    denominator = np.nansum(y, 2) @ weights
    ref = metrics(y, models[0])
    board = []
    anchor = (
        ["2014-01", "2015-01", "2016-01"] if ia else ["1992-01", "1993-01", "1995-10"]
    )
    for name, p in zip(names, models, strict=True):
        sub = tab[tab.model == name].set_index("start")
        base = tab[tab.model == names[0]].set_index("start")
        boot = (
            100
            * (np.nansum(abs(p - y) - abs(models[0] - y), 2) @ weights)
            / denominator
        ).mean(0)
        outrow = metrics(y, p)
        row = {
            "model": name,
            **outrow,
            "avg": sub.wape.mean(),
            "sd": sub.wape.std(ddof=0),
            "worst": sub.wape.max(),
            "start": sub.wape.idxmax(),
            "passes": (sub.wape <= 30).sum(),
            "joint": ((sub.wape <= 30) & (abs(sub.bias) <= 10)).sum(),
            "wins": (sub.wape < base.wape).sum(),
            "anchor": (sub.loc[anchor, "wape"] < base.loc[anchor, "wape"]).sum(),
            "gain": 100 * (1 - outrow["mae"] / ref["mae"]),
            "rmse_delta": outrow["rmse"] - ref["rmse"],
            "lo": np.quantile(boot, 0.025),
            "hi": np.quantile(boot, 0.975),
            **sub[["h13", "h46", "h712", "mase", "rmsse", "without10"]]
            .mean()
            .to_dict(),
        }
        for k in ["high", "sparse"]:
            row[k] = 100 * (sub[k + "_ae"].sum() / base[k + "_ae"].sum() - 1)
        row["ok"] = (
            row["avg"] <= 30
            and abs(row["bias"]) <= 10
            and row["passes"] >= 0.8 * len(sub)
            and row["gain"] >= 5
            and row["rmse_delta"] <= 0
            and row["high"] <= 5
            and row["sparse"] <= 10
            and row["hi"] < 0
            and row["anchor"] == 3
        )
        board.append(row)
    results = pd.DataFrame(board)
    results.to_csv(out / "board.csv", index=False)
    print(results.round(3).to_string(index=False))


if __name__ == "__main__":
    compare(Path(sys.argv[1]))
