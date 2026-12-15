"""Forecast annual bottle volume and convert to dollars at historical prices."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import xgboost as xgb
from astra_annual import (
    ROOT,
    YEARS,
    MEAN,
    allocate,
    annual_design,
    budget,
    digest,
    load_catalog,
    report,
)

SOURCE = ROOT / "annual" / "19a96607ea0e25fb"
NAMES = ("risk_mix", "repeat_tw", "annual", "price12", "price3")


def design(h):
    mask, x, w, _ = annual_design(h)
    units = h[2, :, -12:].sum(1)
    keep = units[mask] > 0
    mask = mask & (units > 0)
    if not np.isfinite(units).all() or units.sum() <= 0:
        raise ValueError("Invalid volume")
    return mask, x[keep], w[keep], units[mask] / units.sum()


def price(h, k):
    amount, units = h[0, :, -k:], h[2, :, -k:]
    positive = units > 0
    n = units.sum(1)
    return np.divide(
        np.where(positive, amount, 0).sum(1), n, out=np.zeros(len(n)), where=n > 0
    )


def predict(panel, cut, model_path):
    h = panel[:, :, :cut]
    if cut < 36 or cut > panel.shape[-1] or not np.isfinite(h[2]).all():
        raise ValueError("Invalid history")
    start = time.perf_counter()
    rows = []
    for t in range(24, cut - 11, 3):
        m, x, w, s = design(h[:, :, :t])
        y = h[2, :, t : t + 12]
        rows.append((x, y[m].sum(1) / y.sum() / s, w))
    a, b, w = [np.concatenate(seq) for seq in zip(*rows, strict=True)]
    dm = xgb.QuantileDMatrix(a, label=b, weight=w / w.mean(), nthread=2)
    model = xgb.train(MEAN, dm, 80)
    model.save_model(model_path)
    mid = time.perf_counter()
    m, x, _, s = design(h)
    volume = budget(h[2].sum(0)).sum() * s * model.inplace_predict(x)
    p = price(h[:, m], 12)
    q = price(h[:, m], 3)
    if np.any(p <= 0):
        raise ValueError("Missing price")
    return (
        m,
        dict(price12=p * volume, price3=np.where(q > 0, q, p) * volume),
        [mid - start, time.perf_counter() - mid],
    )


def run():
    panel, ids, hashes = load_catalog()
    manifest = SOURCE / "manifest.json"
    base = json.loads(manifest.read_text())
    if base["source"] != {str(k): v for k, v in hashes.items()}:
        raise ValueError("Changed data")
    for k, v in base["files"].items():
        if digest(Path(k)) != v:
            raise ValueError(k)
    files = [Path(__file__), Path("docs/ASTRA_VOLUME_PROTOCOL.md"), manifest]
    for y in YEARS:
        check = SOURCE / str(y) / "done.json"
        for k, v in json.loads(check.read_text()).items():
            if digest(Path(k)) != v:
                raise ValueError(k)
        files.extend([check, SOURCE / f"{y}.npz"])
    base.update(
        id="IA-VOLUME-19",
        models=NAMES,
        features="annual_design + weighted historical price",
        files={str(k): digest(k) for k in files},
    )
    dest = (
        ROOT
        / "volume"
        / hashlib.sha256(json.dumps(base, sort_keys=True).encode()).hexdigest()[:16]
    )
    dest.mkdir(parents=True, exist_ok=True)
    print(dest, flush=True)
    if not (dest / "manifest.json").exists():
        base.update(date=datetime.now(UTC).isoformat())
        (dest / "manifest.json").write_text(json.dumps(base, indent=2))
    for y in YEARS:
        target = dest / f"{y}.npz"
        model = dest / f"{y}.ubj"
        done = dest / f"{y}.json"
        if done.exists():
            if json.loads(done.read_text()) != [digest(target), digest(model)]:
                raise ValueError("Changed checkpoint")
            continue
        cut = 12 * (y - 2012)
        known = panel[3, :, :cut].any(1)
        mask, totals, times = predict(panel[:, known], cut, model)
        with np.load(SOURCE / target.name) as f:
            d = dict(f)
        np.testing.assert_array_equal(ids[known], d["ids"])
        for key, total in totals.items():
            d[key] = d["annual"].copy()
            d[key][mask] = allocate(total, d["repeat_tw"][mask])
        d.update(seconds=sum(times), times=times)
        np.savez_compressed(target, **d)
        done.write_text(json.dumps([digest(target), digest(model)]))
        print(y, times, flush=True)
    report(dest, NAMES)


if __name__ == "__main__":
    run()
