"""Shared, matched scoring for new cereal experiments retaining the frozen own baseline."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from astra_phase36 import PREV
from astra_phase36_report import score
from astra_rival33 import REF
from astra_size38 import PHASE, digest, starts


def evaluate(dest, models):
    meta = json.loads((dest / "manifest.json").read_text())
    for f, v in meta["sha"].items():
        if digest(Path(f)) != v:
            raise ValueError(f)
    audit = json.loads((PHASE / "audit.json").read_text())["files"]
    checks = {}
    rows = []
    paths = []
    seconds = 0
    for group, months in starts():
        if len(months) != 12:
            continue
        m = months[0]
        name = f"{m}.npz"
        for folder in [dest, PHASE, PREV, REF]:
            f = folder / name
            checks[str(f)] = digest(f)
            if folder != dest and checks[str(f)] != audit[str(f)]:
                raise ValueError(f)
        with (
            np.load(dest / name) as z,
            np.load(PHASE / name) as ph,
            np.load(PREV / name) as prev,
            np.load(REF / name) as ref,
        ):
            for key in ("own", "own_p", "threshold", "ids"):
                np.testing.assert_array_equal(ph[key], z[key])
            seconds += float(z["seconds"])
            y = prev["actual"]
            np.testing.assert_allclose(y, ref["actual"], atol=1e-6)
            rank = np.argsort(-np.nansum(ref["h"], axis=1), kind="stable").argsort()
            for key in ("middle", "own", *models):
                pred = ref[key] if key == "middle" else z[key]
                prob = None if key == "middle" else z[key + "_p"]
                s = score(y, pred, ph["threshold"], prob)
                e = abs(y - pred)
                for label, idx in {
                    "high": rank < 39,
                    "without10": rank >= 10,
                    "h4_6": np.s_[:, 3:6],
                    "h7_12": np.s_[:, 6:],
                }.items():
                    s[label] = 100 * np.nansum(e[idx]) / np.nansum(y[idx])
                rows.append({"model": key, "group": group, "start": str(m), **s})
                paths.append(
                    pd.DataFrame(
                        {
                            "model": key,
                            "start": str(m),
                            "upc": z["ids"],
                            "n": np.isfinite(y).sum(1),
                            "ae": np.nansum(e, 1),
                            "total": np.nansum(y, 1),
                        }
                    )
                )
    df = pd.DataFrame(rows)
    prod = pd.concat(paths)
    df.to_csv(dest / "origins.csv", index=False)
    prod.to_csv(dest / "products.csv", index=False)
    g = df.groupby("model")
    s = g.sum(numeric_only=True, min_count=1)
    assert (s.n == 52938).all()
    tab = g.wape.agg(["mean", "std", "max"])
    tab["passes"] = df.wape.le(30).groupby(df.model).sum()
    tab["bias"] = 100 * s.error / s.total
    tab["mae"] = s.ae / s.n
    tab["gain"] = 100 * (1 - tab.mae / tab.loc["middle", "mae"])
    tab["rmse"] = np.sqrt(s.se / s.n)
    tab["brier"] = s.brier_all / s.valid_all
    tab["hits"] = s.hits_all
    for col in ["high", "without10", "wape_early", "h4_6", "h7_12"]:
        tab[col] = g[col].mean()
    w = df.pivot(index="start", columns="model", values="wape")
    b = df.pivot(index="start", columns="model", values="brier_all")
    tab["wins"] = w.lt(w.own, axis=0).sum()
    tab["joint"] = (w.lt(w.own, axis=0) & b.lt(b.own, axis=0)).sum()

    def matrix(key, col):
        return (
            prod[prod.model == key]
            .pivot(index="upc", columns="start", values=col)
            .to_numpy()
        )

    draws = np.random.default_rng(42).multinomial(194, np.full(194, 1 / 194), size=2000)
    denom = draws @ matrix("own", "total")
    for key in tab.index:
        change = matrix(key, "ae") - matrix("own", "ae")
        tab.loc[key, "upc_wins"] = (change.sum(1) < 0).sum()
        deltas = (100 * (draws @ change) / denom).mean(1)
        tab.loc[key, ["lo", "hi"]] = np.quantile(deltas, [0.025, 0.975])
    tab.to_csv(dest / "board.csv")
    (dest / "audit.json").write_text(
        json.dumps(
            {
                "files": checks,
                "seconds": seconds,
                "scorer": digest(Path(__file__)),
                "helpers": digest(Path("scripts/astra_phase36_report.py")),
            },
            indent=2,
        )
    )
    print(tab.round(6).T.to_string(), seconds)


if __name__ == "__main__":
    evaluate(Path(sys.argv[1]), sys.argv[2:])
