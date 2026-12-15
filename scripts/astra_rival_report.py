"""Matched path scoring for CER-RIVAL-33."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from astra_rival33 import PLAIN, REF, digest, starts


def run(dest):
    meta = json.loads((dest / "manifest.json").read_text())
    for file, sha in meta["sha"].items():
        if digest(Path(file)) != sha:
            raise ValueError(file)
    paths = []
    records = []
    audit = {}
    seconds = []
    for group, months in starts():
        if len(months) != 12:
            continue
        name = f"{months[0]}.npz"
        files = [folder / name for folder in (dest, REF, PLAIN)]
        audit.update({str(f): digest(f) for f in files})
        with (
            np.load(files[0]) as z,
            np.load(files[1]) as ref,
            np.load(files[2]) as prior,
        ):
            seconds.append(float(z["seconds"]))
            y = z["actual"]
            np.testing.assert_allclose(y, ref["actual"], atol=1e-6)
            np.testing.assert_array_equal(y, prior["actual"])
            np.testing.assert_array_equal(z["ids"], prior["ids"])
            ids = z["ids"]
            obs = np.isfinite(y)
            eligible = obs & (z["threshold"] > 0)
            event = (y > z["threshold"]) & eligible
            ranks = np.argsort(-np.nansum(ref["h"], axis=1), kind="stable").argsort()
            base = ref["middle"]
            models = {
                "middle": base,
                "plain": prior["plain"],
                **{k: z[k] for k in ("direct", "local", "rival")},
            }
            for key, p in models.items():
                if p.shape != (194, 12) or not np.isfinite(p).all() or (p < 0).any():
                    raise ValueError(key)
                e = p - y
                ae = abs(e)
                row = {
                    "model": key,
                    "start": str(months[0]),
                    "group": group,
                    "n": obs.sum(),
                    "actual": np.nansum(y),
                    "ae": np.nansum(ae),
                    "se": np.nansum(e**2),
                    "error": np.nansum(e),
                    "wape": 100 * np.nansum(ae) / np.nansum(y),
                    "bias": 100 * np.nansum(e) / np.nansum(y),
                    "events": event.sum(),
                    "eligible": eligible.sum(),
                    "spike_ae": ae[event].sum(),
                }
                if key in ("local", "rival"):
                    prob = z[key + "_p"]
                    if not (np.isfinite(prob) & (prob >= 0) & (prob <= 1)).all():
                        raise ValueError("Invalid probability")
                    row["brier_sum"] = ((prob - event) ** 2)[eligible].sum()
                    row["size_ae"] = abs(z[key + "_size"] - y)[event].sum()
                for label, idx in {
                    "high": ranks < 39,
                    "without10": ranks >= 10,
                    "h1_3": np.s_[:, :3],
                    "h4_6": np.s_[:, 3:6],
                    "h7_12": np.s_[:, 6:],
                }.items():
                    row[label] = 100 * np.nansum(ae[idx]) / np.nansum(y[idx])
                records.append(row)
                paths.append(
                    pd.DataFrame(
                        {
                            "start": str(months[0]),
                            "model": key,
                            "upc": ids,
                            "actual": np.nansum(y, 1),
                            "ae": np.nansum(ae, 1),
                            "n": obs.sum(1),
                        }
                    )
                )
    df = pd.DataFrame(records)
    df.to_csv(dest / "origins.csv", index=False)
    products = pd.concat(paths)
    products.to_csv(dest / "products.csv", index=False)
    g = df.groupby("model")
    tab = g.wape.agg(["mean", "std", "max"])
    totals = g.sum(numeric_only=True, min_count=1)
    assert (totals.n == 52938).all()
    tab["passes"] = df.wape.le(30).groupby(df.model).sum()
    tab["bias"] = 100 * totals.error / totals.actual
    tab["mae"] = totals.ae / totals.n
    tab["rmse"] = np.sqrt(totals.se / totals.n)
    tab["gain"] = 100 * (1 - tab.mae / tab.loc["middle", "mae"])
    tab["brier"] = totals.brier_sum / totals.eligible
    tab["size_mae"] = totals.size_ae / totals.events
    tab["spike_mae"] = totals.spike_ae / totals.events
    for col in ("high", "without10", "h1_3", "h4_6", "h7_12"):
        tab[col] = g[col].mean()
    draws = np.random.default_rng(42).multinomial(194, np.full(194, 1 / 194), size=2000)

    def matrix(key, field):
        return (
            products[products.model == key]
            .pivot(index="upc", columns="start", values=field)
            .to_numpy()
        )

    denom = draws @ matrix("middle", "actual")
    for key in tab.index:
        diff = 100 * (draws @ (matrix(key, "ae") - matrix("middle", "ae"))) / denom
        tab.loc[key, ["lo", "hi"]] = np.quantile(diff.mean(1), [0.025, 0.975])
    tab.to_csv(dest / "board.csv")
    (dest / "audit.json").write_text(
        json.dumps(
            {"files": audit, "scorer": digest(Path(__file__)), "seconds": sum(seconds)},
            indent=2,
        )
    )
    print(tab.round(4).to_string())
    print("seconds", sum(seconds))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
