"""CER-STORE-40. Phase-specific store mix learned at each inner cutoff."""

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
    PERIODS,
    PREV,
    ROOT,
    calendar,
    cohort,
    combine,
    digest,
    monthly,
    panel,
    snapshot,
    starts,
)
from astra_size38 import PHASE
from cereal_benchmark import SOURCE

CODES = list("BCGLS")


def read_shop(ids):
    code = np.full((len(ids), 399, 147), -1, dtype=np.int8)
    cash = np.zeros(code.shape, dtype=np.float32)
    for rows in pd.read_csv(
        SOURCE,
        usecols=["OK", "UPC", "WEEK", "STORE", "MOVE", "QTY", "PRICE", "SALE"],
        chunksize=250000,
    ):
        d = rows.loc[rows.OK == 1]
        i = np.searchsorted(ids, d.UPC)
        np.testing.assert_array_equal(ids[i], d.UPC)
        idx = (i, d.WEEK.to_numpy() - 1, d.STORE.to_numpy())
        cat = pd.Categorical(d.SALE, categories=CODES)
        if ((cat.codes < 0) & d.SALE.notna()).any():
            raise ValueError("Unexpected sale code")
        code[idx] = cat.codes + 1
        cash[idx] = d.PRICE * d.MOVE / d.QTY
    return code, cash


def exposure(code, cash):
    regular = code[:, -26:] == 0
    n = regular.sum(1)
    total = np.where(regular, cash[:, -26:], 0).sum(1, dtype=float)
    prior = total.sum(1) / np.maximum(n.sum(1), 1)
    weights = (total + 4 * prior[:, None]) / (n + 4)
    weights[prior <= 0] = 1
    recent = code[:, -104:]
    known = recent >= 0
    count = known.sum(2)
    denom = (known * weights[:, None, :]).sum(2)
    shares = []
    for k in range(1, len(CODES) + 1):
        sale = recent == k
        equal = sale.sum(2) / np.maximum(1, count)
        weighted = (sale * weights[:, None, :]).sum(2) / np.where(denom > 0, denom, 1)
        shares.append(np.stack([equal, weighted]))
    return np.where(count > 0, np.stack(shares, axis=1), np.nan)


def timing(shares, widths):
    offset = np.arange(-shares.shape[-1], 0)
    horizon = np.arange(sum(widths))
    ok = np.isfinite(shares).astype(float)
    clean = np.nan_to_num(shares)
    out = []
    for p in PERIODS:
        bucket = (offset[:, None] % p == np.arange(p)).astype(float)
        n = ok @ bucket
        phase = np.divide(clean @ bucket, n, out=np.full_like(n, np.nan), where=n > 0)
        weeks = phase[..., horizon % p]
        parts = np.split(weeks, np.cumsum(widths)[:-1], axis=-1)
        out.append(
            np.stack(
                [np.stack([part.mean(-1), part.max(-1)], axis=-1) for part in parts]
            )
        )
    return (
        np.concatenate(out, axis=-1)
        .transpose(0, 3, 1, 2, 4)
        .reshape(len(widths), shares.shape[2], 2, -1)
    )


def sample(h, ids, shop, m):
    months = pd.period_range(m, periods=12, freq="M")
    x, a, _, base, med, widths = snapshot(h, ids, months)
    extra = timing(exposure(*shop), widths)
    return x, a, extra, base, med, widths


def forecast(data, ids, shop, mask, months, cache):
    cut = int((calendar(data.shape[-1]) < months[0]).sum())
    if calendar(cut + 1)[-1] != months[0] or len(months) != 12:
        raise ValueError("Cutoff")
    h = data[:, :, :cut]
    dates = calendar(cut)
    closed = dates.unique()[1:]
    rows = []
    for i, m in enumerate(closed):
        n = int((dates < m).sum())
        valid = np.isfinite(h[0, :, :n]).sum(1) >= 26
        if not valid.any():
            continue
        if m not in cache:
            cache[m] = sample(
                h[:, valid, :n], ids[valid], tuple(z[valid, :n] for z in shop), m
            )
        x, a, g, b, med, widths = cache[m]
        for j, t in enumerate(closed[i : i + 12]):
            target = h[0, valid][:, dates == t]
            if target.shape[1] != widths[j]:
                raise ValueError("Incomplete target")
            y = target.mean(1)
            ok = (b > 0) & np.isfinite(y)
            rows.append(
                (
                    x[j, ok],
                    a[j, ok],
                    g[j, ok],
                    y[ok] / b[ok],
                    (y > 1.5 * med)[ok],
                    np.sqrt(b[ok]),
                )
            )
    x, a, g, y, event, w = [np.concatenate(v) for v in zip(*rows, strict=True)]
    q, qa, qg, b, med, widths = sample(
        h[:, mask], ids[mask], tuple(v[mask, :cut] for v in shop), months[0]
    )
    q = q.reshape(-1, q.shape[-1])
    qa = qa.reshape(-1, qa.shape[-1])
    qg = qg.reshape(-1, 2, qg.shape[-1])
    scale = b[:, None] * widths
    threshold = 1.5 * med[:, None] * widths
    limit = np.divide(
        threshold, scale, out=np.zeros_like(scale), where=scale > 0
    ).T.ravel()

    def train(z, v, target, weights, params):
        dm = xgb.DMatrix(z, label=target, weight=weights / weights.mean(), nthread=2)
        return xgb.train(params, dm, 60).inplace_predict(v)

    normal = train(
        x[~event], q, y[~event], w[~event], {**PARAM, "quantile_alpha": [0.5, 0.7, 0.9]}
    )
    spike = train(
        x[event], q, y[event], w[event], {**PARAM, "quantile_alpha": [0.1, 0.5, 0.9]}
    )
    params = {k: v for k, v in PARAM.items() if k != "quantile_alpha"}
    params["objective"] = "binary:logistic"
    out = {"threshold": threshold}
    for key, i in [("own", None), ("codes", 0), ("stores", 1)]:
        z = np.column_stack([x, a] if i is None else [x, a, g[:, i]])
        v = np.column_stack([q, qa] if i is None else [q, qa, qg[:, i]])
        p = train(z, v, event.astype(float), w, params)
        out[key + "_p"] = p.reshape(12, -1).T
        out[key] = combine(p, normal, spike, limit)[0].reshape(12, -1).T * scale
    return out


def run():
    files = [
        Path(__file__),
        Path("docs/ASTRA_STORE40_PROTOCOL.md"),
        PHASE / "audit.json",
        Path("scripts/astra_phase36.py"),
        Path("scripts/astra_rival33.py"),
        Path("scripts/astra_plan31.py"),
    ]
    cfg = {
        "id": "CER-STORE-40",
        "source": DIGEST,
        "sha": {str(f): digest(f) for f in files},
        "params": PARAM,
        "rounds": 60,
        "test": None,
        "versions": [xgb.__version__, pd.__version__, np.__version__],
    }
    dest = ROOT / "store40" / hashlib.sha256(json.dumps(cfg).encode()).hexdigest()[:16]
    dest.mkdir(parents=True, exist_ok=True)
    print(dest, flush=True)
    meta = dest / "manifest.json"
    if not meta.exists():
        meta.write_text(
            json.dumps({**cfg, "date": datetime.now(UTC).isoformat()}, indent=2)
        )
    audit = json.loads((PHASE / "audit.json").read_text())["files"]
    data, ids = panel()
    shop = read_shop(ids)
    mask = cohort(data)
    cache = {}
    for _, months in starts():
        if len(months) != 12:
            continue
        path = dest / f"{months[0]}.npz"
        for folder in (PHASE, PREV):
            f = folder / path.name
            if digest(f) != audit[str(f)]:
                raise ValueError(f)
        if not path.exists():
            now = time.perf_counter()
            out = forecast(data, ids, shop, mask, months, cache)
            if any(
                v.shape != (194, 12) or not np.isfinite(v).all() or (v < 0).any()
                for v in out.values()
            ):
                raise ValueError("Invalid output")
            np.savez_compressed(
                dest / "tmp.npz",
                **out,
                ids=ids[mask],
                seconds=time.perf_counter() - now,
            )
            (dest / "tmp.npz").replace(path)
        with (
            np.load(path) as z,
            np.load(PHASE / path.name) as ph,
            np.load(PREV / path.name) as prev,
        ):
            for key in ("own", "own_p", "threshold", "ids"):
                np.testing.assert_array_equal(z[key], ph[key])
            np.testing.assert_array_equal(
                monthly(data[0, mask], months)[0], prev["actual"]
            )
            print(months[0], round(float(z["seconds"]), 2), flush=True)


if __name__ == "__main__":
    run()
