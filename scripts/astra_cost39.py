"""Learn the economic loss difference on closed fixed-origin forecast paths."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_phase36 import PREV
from astra_rival33 import REF
from astra_size38 import PHASE, ROOT, digest, starts

SIZE = ROOT / "size38/a09b77d15d4be750"
PARAM = {
    "seed": 42,
    "nthread": 2,
    "base_score": 0,
    "max_depth": 2,
    "eta": 0.06,
    "tree_method": "hist",
    "objective": "reg:squarederror",
    "min_child_weight": 40,
}


def design(p, s, prob, t):
    delta = s - p
    lead = np.broadcast_to(np.arange(12), p.shape)
    return np.stack(
        [prob, np.log1p(p), np.log1p(s), delta / np.maximum(p, 1), np.log1p(t), lead],
        axis=2,
    ), (delta > 0) & (t > 0)


def decide(current, issued, labels):
    prior = [m for m in issued if m + 12 <= current]
    p, s, prob, t = issued[current]
    x, ok = design(p, s, prob, t)
    if not prior:
        return p.copy(), 0
    rows = []
    for m in prior:
        a, b, r, threshold = issued[m]
        values, valid = design(a, b, r, threshold)
        y = labels[m]
        valid &= np.isfinite(y)
        repeat = np.array(
            [sum(old <= m + j < old + 12 for old in prior) for j in range(12)]
        )
        diff = (b - a)[valid]
        gain = abs(a - y) - abs(b - y)
        rows.append((values[valid], gain[valid] / diff, ((b - a) / repeat)[valid]))
    train, target, weight = [np.concatenate(v) for v in zip(*rows, strict=True)]
    if not len(target):
        return p.copy(), 0
    dm = xgb.DMatrix(train, label=target, weight=weight / weight.mean(), nthread=2)
    model = xgb.train(PARAM, dm, 60)
    score = model.inplace_predict(x.reshape(-1, x.shape[-1])).reshape(p.shape)
    return np.where(ok & (score > 0), s, p), len(prior)


def run():
    files = [Path(__file__), Path("docs/ASTRA_COST_PROTOCOL.md"), SIZE / "audit.json"]
    cfg = {
        "id": "CER-COST-39",
        "files": {str(p): digest(p) for p in files},
        "params": PARAM,
        "rounds": 60,
        "test": None,
        "versions": [xgb.__version__, pd.__version__, np.__version__],
    }
    dest = ROOT / "cost39" / hashlib.sha256(json.dumps(cfg).encode()).hexdigest()[:16]
    dest.mkdir(exist_ok=True, parents=True)
    print(dest)
    hashes = json.loads(files[-1].read_text())["files"]
    rows = []
    issued = {}
    labels = {}
    for _, months in starts():
        if len(months) != 12:
            continue
        m = months[0]
        name = f"{m}.npz"
        for folder in [SIZE, PHASE, PREV, REF]:
            f = folder / name
            if digest(f) != hashes[str(f)]:
                raise ValueError(f)
        with np.load(SIZE / name) as z, np.load(PHASE / name) as ph:
            issued[m] = (ph["own"], z["size0"], ph["own_p"], ph["threshold"])
        path = dest / name
        if not path.exists():
            start = time.perf_counter()
            pred, n = decide(m, issued, labels)
            np.savez_compressed(
                dest / "tmp.npz", pred=pred, n=n, seconds=time.perf_counter() - start
            )
            (dest / "tmp.npz").replace(path)
        with (
            np.load(path) as out,
            np.load(PREV / name) as old,
            np.load(REF / name) as ref,
        ):
            pred = out["pred"]
            own = issued[m][0]
            y = old["actual"]
            labels[m] = y
            if not np.isfinite(pred).all() or not np.all(
                (pred == own) | (pred == issued[m][1])
            ):
                raise ValueError("Forecast")
            changed = (own != pred) & np.isfinite(y)
            gain = (abs(y - own) - abs(y - pred))[changed]
            for k, p in [("own", own), ("middle", ref["middle"]), ("cost", pred)]:
                e = p - y
                rows.append(
                    {
                        "model": k,
                        "start": str(m),
                        "paths": int(out["n"]),
                        "n": np.isfinite(y).sum(),
                        "alerts": int((pred != own).sum()),
                        "observed_alerts": changed.sum(),
                        "saved": gain[gain > 0].sum(),
                        "lost": -gain[gain < 0].sum(),
                        "actual": np.nansum(y),
                        "error": np.nansum(e),
                        "ae": np.nansum(abs(e)),
                        "se": np.nansum(e**2),
                        "wape": 100 * np.nansum(abs(e)) / np.nansum(y),
                    }
                )
    df = pd.DataFrame(rows)
    df.to_csv(dest / "origins.csv", index=False)
    boards = []
    for part, d in [("all", df), ("closed", df[df.paths > 0])]:
        g = d.groupby("model")
        t = g.sum(numeric_only=True)
        tab = g.wape.agg(["count", "mean", "std", "max"])
        tab["passes"] = d.wape.le(30).groupby(d.model).sum()
        tab["bias"] = 100 * t.error / t.actual
        tab["mae"] = t.ae / t.n
        tab["rmse"] = np.sqrt(t.se / t.n)
        tab["gain"] = 100 * (1 - tab.mae / tab.loc["middle", "mae"])
        tab["subset"] = part
        boards.append(tab)
    board = pd.concat(boards)
    board.to_csv(dest / "board.csv")
    (dest / "manifest.json").write_text(
        json.dumps({**cfg, "date": datetime.now(UTC).isoformat()}, indent=2)
    )
    print(board.round(4).to_string())
    print(t.loc["cost", ["alerts", "observed_alerts", "saved", "lost"]])


if __name__ == "__main__":
    run()
