"""Matched forecast evaluation, CER-PHASE-36."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from astra_phase36 import PREV, digest, starts
from astra_rival33 import REF


def score(y, p, threshold, prob):
    observed = np.isfinite(y)
    if not np.isfinite(p).all() or p.shape != y.shape or (p < 0).any():
        raise ValueError("Invalid revenue")
    err = p - y
    abs_err = abs(err)
    total = np.nansum(y)
    out = {
        "n": observed.sum(),
        "total": total,
        "ae": np.nansum(abs_err),
        "se": np.nansum(err**2),
        "error": np.nansum(err),
        "wape": 100 * np.nansum(abs_err) / total,
    }
    for key, idx in [
        ("early", slice(0, 3)),
        ("later", slice(3, None)),
        ("all", slice(None)),
    ]:
        out["wape_" + key] = 100 * np.nansum(abs_err[:, idx]) / np.nansum(y[:, idx])
        if prob is None:
            continue
        if not np.isfinite(prob).all() or prob.min() < 0 or prob.max() > 1:
            raise ValueError("Invalid probability")
        valid = (observed & (threshold > 0))[:, idx]
        e = (y > threshold)[:, idx][valid]
        r = prob[:, idx][valid]
        out["brier_" + key] = ((r - e) ** 2).sum()
        out["valid_" + key] = len(r)
        out["events_" + key] = e.sum()
        out["hits_" + key] = e[np.argsort(-r, kind="stable")[: e.sum()]].sum()
    return out


def run(dest):
    meta = json.loads((dest / "manifest.json").read_text())
    for path, value in meta["sha"].items():
        if digest(Path(path)) != value:
            raise ValueError(path)
    audit = json.loads((PREV / "audit.json").read_text())
    rows = []
    paths = []
    seconds = 0
    checks = {}
    for group, months in starts():
        if len(months) != 12:
            continue
        name = f"{months[0]}.npz"
        for folder in [dest, REF, PREV]:
            f = folder / name
            checks[str(f)] = digest(f)
            if folder != dest and checks[str(f)] != audit["files"][str(f)]:
                raise ValueError(f)
        with (
            np.load(dest / name) as z,
            np.load(REF / name) as ref,
            np.load(PREV / name) as prev,
        ):
            seconds += float(z["seconds"])
            y = prev["actual"]
            for key in ("local", "local_p", "threshold", "ids"):
                np.testing.assert_array_equal(z[key], prev[key])
            for key in ("middle", "local", "own", "family"):
                p = ref[key] if key == "middle" else z[key]
                prob = None if key == "middle" else z[key + "_p"]
                rows.append(
                    {
                        "model": key,
                        "start": str(months[0]),
                        "group": group,
                        **score(y, p, z["threshold"], prob),
                    }
                )
                paths.append(
                    pd.DataFrame(
                        {
                            "model": key,
                            "start": str(months[0]),
                            "upc": z["ids"],
                            "ae": np.nansum(abs(p - y), 1),
                            "total": np.nansum(y, 1),
                        }
                    )
                )
    df = pd.DataFrame(rows)
    df.to_csv(dest / "origins.csv", index=False)
    prod = pd.concat(paths)
    prod.to_csv(dest / "products.csv", index=False)
    g = df.groupby("model")
    s = g.sum(numeric_only=True, min_count=1)
    assert (s.n == 52938).all()
    board = g.wape.agg(["mean", "std", "max"])
    board["passes"] = df.wape.le(30).groupby(df.model).sum()
    board["bias"] = 100 * s.error / s.total
    board["mae"] = s.ae / s.n
    board["rmse"] = np.sqrt(s.se / s.n)
    board["gain"] = 100 * (1 - board.mae / board.loc["middle", "mae"])
    for k in ("early", "later", "all"):
        board["brier_" + k] = s["brier_" + k] / s["valid_" + k]
        board["hits_" + k] = s["hits_" + k]
        if k != "all":
            board["wape_" + k] = g["wape_" + k].mean()
    w = df.pivot(index="start", columns="model", values="wape")
    b = df.pivot(index="start", columns="model", values="brier_all")
    board["wins"] = (w.lt(w.local, axis=0) & b.lt(b.local, axis=0)).sum()
    draws = np.random.default_rng(42).multinomial(194, np.full(194, 1 / 194), size=2000)

    def matrix(k, field):
        return (
            prod[prod.model == k]
            .pivot(index="upc", columns="start", values=field)
            .to_numpy()
        )

    denom = draws @ matrix("local", "total")
    for k in board.index:
        delta = (
            100 * (draws @ (matrix(k, "ae") - matrix("local", "ae"))) / denom
        ).mean(1)
        board.loc[k, ["lo", "hi"]] = np.quantile(delta, [0.025, 0.975])
    board.to_csv(dest / "board.csv")
    (dest / "audit.json").write_text(
        json.dumps(
            {"seconds": seconds, "files": checks, "code": digest(Path(__file__))},
            indent=2,
        )
    )
    print(board.round(6).T.to_string())
    print(seconds)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
