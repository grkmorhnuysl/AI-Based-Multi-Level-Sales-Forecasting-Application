"""Equal-weight forecasts from three quarterly training schedules."""

import json
import hashlib
import time
from pathlib import Path
from datetime import UTC, datetime

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_quantity import (
    design,
    allocate,
    MEAN,
    budget,
    load_catalog,
    digest,
    ROOT,
    report,
)
from astra_quantity_check import DEST as SOURCE

NAMES = ("price3", "repeat_tw", "risk_mix", "quantity", "feb", "mar", "phase")


def fit_schedule(panel, cut, phase, path):
    if phase not in (0, 1, 2) or not 27 <= cut <= panel.shape[-1]:
        raise ValueError("Invalid phase or cutoff")
    h = panel[:, :, :cut]
    totals = h[2].sum(0)
    if not np.isfinite(totals).all() or (totals <= 0).any():
        raise ValueError("Missing units")
    start = time.perf_counter()
    rows = []
    for t in range(24 + phase, cut, 3):
        known = h[3, :, :t].any(1)
        m, x, w, scale, _ = design(h[:, known, :t])
        stop = min(t + 12, cut)
        y = h[2, known, t:stop][m] / totals[t:stop] / scale[:, None]
        rows.append(
            (
                x[:, : stop - t].reshape(-1, x.shape[-1]),
                y.ravel(),
                np.repeat(w, stop - t),
            )
        )
    a, b, w = [np.concatenate(seq) for seq in zip(*rows, strict=True)]
    del rows
    model = xgb.train(
        MEAN, xgb.QuantileDMatrix(a, label=b, weight=w / w.mean(), nthread=2), 80
    )
    model.save_model(path)
    mid = time.perf_counter()
    m, q, _, scale, _ = design(h)
    raw = model.inplace_predict(q.reshape(-1, q.shape[-1])).reshape(-1, 12)
    pred = raw * scale[:, None] * budget(totals)
    return m, pred, [mid - start, time.perf_counter() - mid]


def run():
    panel, ids, hashes = load_catalog()
    parent = SOURCE / "manifest.json"
    meta = json.loads(parent.read_text())
    if meta["source"] != {str(k): v for k, v in hashes.items()} or meta["versions"] != [
        np.__version__,
        pd.__version__,
        xgb.__version__,
    ]:
        raise ValueError("Source or environment changed")
    for f, v in meta["files"].items():
        if digest(Path(f)) != v:
            raise ValueError(f)
    files = [
        parent,
        Path(__file__),
        Path("docs/ASTRA_PHASE_PROTOCOL.md"),
        Path("scripts/astra_quantity_check.py"),
    ]
    sources = {}
    for c in meta["validation"]:
        key = str(c if c % 12 else 2012 + c // 12)
        f = SOURCE / f"{key}.npz"
        if [digest(f), digest(f.with_suffix(".ubj"))] != json.loads(
            f.with_suffix(".json").read_text()
        ):
            raise ValueError(f)
        files.append(f)
        sources[c] = f
    meta.pop("date")
    meta.update(
        id="IA-PHASE-27",
        models=NAMES,
        train="quarterly schedules from Jan, Feb, Mar 2014",
        weights=[1 / 3] * 3,
        files={str(k): digest(k) for k in files},
    )
    dest = (
        ROOT
        / "phase"
        / hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
    )
    dest.mkdir(parents=True, exist_ok=True)
    print(dest, flush=True)
    manifest = dest / "manifest.json"
    if not manifest.exists():
        manifest.write_text(
            json.dumps(dict(meta, date=datetime.now(UTC).isoformat()), indent=2)
        )
    for c, f in sources.items():
        folder = dest / f.stem
        folder.mkdir(exist_ok=True)
        with np.load(f) as z:
            d = {
                k: z[k]
                for k in (
                    "ids",
                    "actual",
                    "quantity",
                    "repeat_tw",
                    "price3",
                    "use",
                    "seconds",
                )
            }
            if c % 12 == 0:
                d.update(
                    {
                        k: z[k]
                        for k in (
                            "past",
                            "core",
                            "recent",
                            "risk_mix",
                            "unknown",
                            "launches",
                        )
                    }
                )
        known = panel[3, :, :c].any(1)
        np.testing.assert_array_equal(ids[known], d["ids"])
        m = d["use"]
        for j, k in enumerate(["feb", "mar"], 1):
            path = folder / f"{k}.npz"
            model = path.with_suffix(".ubj")
            done = path.with_suffix(".json")
            if not done.exists():
                take, q, times = fit_schedule(panel[:, known, :c], c, j, model)
                np.testing.assert_array_equal(m, take)
                np.savez_compressed(path, qty=q, times=times)
                done.write_text(json.dumps([digest(path), digest(model)]))
            if json.loads(done.read_text()) != [digest(path), digest(model)]:
                raise ValueError(path)
            with np.load(path) as z:
                d[k] = d["price3"].copy()
                d[k][m] = allocate(d["price3"][m].sum(1), z["qty"])
                d["seconds"] = float(d["seconds"]) + z["times"].sum()
        d["phase"] = d["price3"].copy()
        d["phase"][m] = np.mean([d[k][m] for k in ("quantity", "feb", "mar")], axis=0)
        np.testing.assert_allclose(d["phase"].sum(1), d["price3"].sum(1))
        target = dest / f.name
        sha = target.with_suffix(".sha256")
        if not sha.exists():
            np.savez_compressed(target, **d)
            sha.write_text(digest(target))
        if digest(target) != sha.read_text():
            raise ValueError(target)
        print(c, d["seconds"], flush=True)
    report(dest, NAMES)


if __name__ == "__main__":
    run()
