"""CER-SIZE-38. Fixed occurrence probabilities, factorial amount ablation."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_phase36 import (
    DIGEST,
    PARAM,
    ROOT,
    calendar,
    cohort,
    combine,
    digest,
    panel,
    snapshot,
    starts,
)

PHASE = ROOT / "phase36/101ef3804fbd1610"


def amount(data, ids, mask, months, cache, prob):
    history = data[:, :, calendar(data.shape[-1]) < months[0]]
    n = history.shape[-1]
    if calendar(n + 1)[-1] != months[0] or len(months) != 12:
        raise ValueError("Cutoff")
    dates = calendar(n)
    closed = dates.unique()[1:]
    rows = []
    for i, m in enumerate(closed):
        cut = int((dates < m).sum())
        valid = np.isfinite(history[0, :, :cut]).sum(1) >= 26
        if not valid.any():
            continue
        if m not in cache:
            cache[m] = snapshot(
                history[:, valid, :cut],
                ids[valid],
                pd.period_range(m, periods=12, freq="M"),
            )
        f, a, _, b, med, widths = cache[m]
        for j, t in enumerate(closed[i : i + 12]):
            target = history[0, valid][:, dates == t]
            if target.shape[1] != widths[j]:
                raise ValueError("Partial target")
            y = target.mean(1)
            ok = (b > 0) & np.isfinite(y)
            rows.append(
                (f[j, ok], a[j, ok], y[ok] / b[ok], (y > 1.5 * med)[ok], np.sqrt(b[ok]))
            )
    x, a, y, e, w = [np.concatenate(c) for c in zip(*rows, strict=True)]
    f, u, _, b, med, widths = snapshot(history[:, mask], ids[mask], months)
    q = f.reshape(-1, f.shape[2])
    scale = b[:, None] * widths
    threshold = 1.5 * med[:, None] * widths
    limit = np.divide(
        threshold, scale, out=np.zeros_like(scale), where=scale > 0
    ).T.ravel()

    def train(z, r, idx, levels):
        weights = w[idx]
        dm = xgb.DMatrix(
            z[idx], label=y[idx], weight=weights / weights.mean(), nthread=2
        )
        return xgb.train({**PARAM, "quantile_alpha": levels}, dm, 60).inplace_predict(r)

    normal = []
    spikes = []
    for z, r in [
        (x, q),
        (np.column_stack([x, a]), np.column_stack([q, u.reshape(-1, u.shape[2])])),
    ]:
        normal.append(train(z, r, ~e, [0.5, 0.7, 0.9]))
        spikes.append(train(z, r, e, [0.1, 0.5, 0.9]))
    out = {}
    for key, i, j in [
        ("own", 0, 0),
        ("spike", 0, 1),
        ("regular", 1, 0),
        ("both", 1, 1),
    ]:
        v, s = combine(prob.T.ravel(), normal[i], spikes[j], limit)
        out[key] = v.reshape(12, -1).T * scale
        out["size" + str(j)] = s.reshape(12, -1).T * scale
    return out


def run():
    files = [
        Path(__file__),
        Path("docs/ASTRA_SIZE_PROTOCOL.md"),
        Path("scripts/astra_phase36.py"),
        PHASE / "audit.json",
    ]
    cfg = {
        "id": "CER-SIZE-38",
        "source": DIGEST,
        "files": {str(f): digest(f) for f in files},
        "params": PARAM,
        "rounds": 60,
        "test": None,
        "versions": [np.__version__, pd.__version__, xgb.__version__],
    }
    dest = ROOT / "size38" / hashlib.sha256(json.dumps(cfg).encode()).hexdigest()[:16]
    dest.mkdir(parents=True, exist_ok=True)
    print(dest, flush=True)
    meta = dest / "manifest.json"
    if not meta.exists():
        meta.write_text(
            json.dumps({**cfg, "date": datetime.now(UTC).isoformat()}, indent=2)
        )
    audit = json.loads((PHASE / "audit.json").read_text())
    data, ids = panel()
    mask = cohort(data)
    cache = {}
    for _, months in starts():
        if len(months) != 12:
            continue
        path = dest / f"{months[0]}.npz"
        prev = PHASE / path.name
        if digest(prev) != audit["files"][str(prev)]:
            raise ValueError(prev)
        with np.load(prev) as z:
            np.testing.assert_array_equal(ids[mask], z["ids"])
            if not path.exists():
                now = time.perf_counter()
                out = amount(data, ids, mask, months, cache, z["own_p"])
                np.testing.assert_array_equal(out["own"], z["own"])
                if any(not np.isfinite(v).all() or (v < 0).any() for v in out.values()):
                    raise ValueError("Invalid forecast")
                np.savez_compressed(
                    dest / "tmp.npz", **out, seconds=time.perf_counter() - now
                )
                (dest / "tmp.npz").replace(path)
            with np.load(path) as locked:
                np.testing.assert_array_equal(locked["own"], z["own"])
                print(months[0], round(float(locked["seconds"]), 2), flush=True)


if __name__ == "__main__":
    run()
