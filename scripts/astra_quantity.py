"""Direct monthly bottle shares and annual-volume reconciliation."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_catalog_report import report
from astra_recurrence import features
from astra_volume import (
    ROOT,
    MEAN,
    YEARS,
    price,
    budget,
    allocate,
    load_catalog,
    digest,
)
from astra_offset import CUTS

JAN = ROOT / "volume" / "3ee3950bdfe8ddb5"
OTHER = ROOT / "offset" / "04778d7f67f7c66d"
NAMES = ("price3", "repeat_tw", "risk_mix", "direct", "quantity")


def design(h):
    use, x, w, _ = features(h)
    units = h[2, :, -24:]
    total = units.sum(0)
    if not np.isfinite(units).all() or (units < 0).any() or (total <= 0).any():
        raise ValueError("Incomplete volume")
    good = units[use, -12:].sum(1) > 0
    use[use] = good
    share = units[use] / total
    level = share[:, -12:].mean(1)
    rel = share / level[:, None]
    base = price(h[:, use], 12)
    if not np.all(np.isfinite(base) & (base > 0)):
        raise ValueError("Missing historical price")
    p = price(h[:, use], 3)
    old = h[0, use, -24:]
    ratios = (
        np.divide(old, units[use], out=np.full(old.shape, np.nan), where=units[use] > 0)
        / base[:, None]
    )
    extra = np.stack(
        [rel[:, -12:], rel[:, :12], ratios[:, -12:], ratios[:, :12]], axis=2
    )
    return (
        use,
        np.concatenate([x[good], extra.astype("float32")], axis=2),
        w[good],
        level,
        np.where(p > 0, p, base),
    )


def forecast(panel, cut, path):
    if not 27 <= cut <= panel.shape[-1]:
        raise ValueError("Bad cutoff")
    h = panel[:, :, :cut]
    totals = h[2].sum(0)
    if not np.isfinite(totals).all() or (totals <= 0).any():
        raise ValueError("Missing ledger")
    start = time.perf_counter()
    rows = []
    for t in range(24, cut, 3):
        known = h[3, :, :t].any(1)
        mask, x, w, level, _ = design(h[:, known, :t])
        target = h[2, known, t : t + 12][mask] / totals[t : t + 12] / level[:, None]
        n = target.shape[1]
        rows.append(
            (x[:, :n].reshape(-1, x.shape[-1]), target.ravel(), np.repeat(w, n))
        )
    a, b, w = [np.concatenate(c) for c in zip(*rows, strict=True)]
    del rows
    dm = xgb.QuantileDMatrix(a, label=b, weight=w / w.mean(), nthread=2)
    model = xgb.train(MEAN, dm, 80)
    model.save_model(path)
    mid = time.perf_counter()
    mask, x, _, level, p = design(h)
    raw = model.inplace_predict(x.reshape(-1, x.shape[-1])).reshape(-1, 12)
    counts = raw * level[:, None] * budget(totals)
    if not np.isfinite(counts).all() or (counts <= 0).any():
        raise ValueError("Invalid quantity prediction")
    return mask, counts, p, [mid - start, time.perf_counter() - mid]


def inputs():
    paths = {}
    for c in [*(12 * (y - 2012) for y in YEARS), *CUTS]:
        if c % 12:
            f = OTHER / str(c) / "paths.npz"
            expected = json.loads((f.parent / "done.json").read_text())[str(f)]
        else:
            f = JAN / f"{2012 + c // 12}.npz"
            expected = json.loads(f.with_suffix(".json").read_text())[0]
        if digest(f) != expected:
            raise ValueError(f)
        paths[c] = f
    return paths


def run():
    panel, ids, hashes = load_catalog()
    paths = inputs()
    files = [
        Path(__file__),
        Path("docs/ASTRA_QUANTITY_PROTOCOL.md"),
        *paths.values(),
        *[
            Path(f"scripts/astra_{k}.py")
            for k in (
                "volume",
                "annual",
                "catalog_data",
                "catalog_report",
                "share",
                "recurrence",
                "repeat",
                "iowa",
                "iowa_data",
                "offset",
                "catalog",
                "report",
                "compare",
            )
        ],
    ]
    meta = dict(
        id="IA-QUANTITY-26",
        dataset="Iowa USD",
        source=hashes,
        params=MEAN,
        rounds=80,
        models=NAMES,
        train="2012 to previous month, quarterly from 2014",
        validation=list(paths),
        test=None,
        features="recurrence, lagged relative unit shares and prices",
        versions=[np.__version__, pd.__version__, xgb.__version__],
        files={str(f): digest(f) for f in files},
    )
    dest = (
        ROOT
        / "quantity"
        / hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
    )
    print(dest, flush=True)
    dest.mkdir(parents=True, exist_ok=True)
    manifest = dest / "manifest.json"
    if not manifest.exists():
        manifest.write_text(
            json.dumps(dict(meta, date=datetime.now(UTC).isoformat()), indent=2)
        )
    for c, f in paths.items():
        key = str(c if c % 12 else 2012 + c // 12)
        target = dest / f"{key}.npz"
        model = dest / f"{key}.ubj"
        done = dest / f"{key}.json"
        if done.exists():
            if json.loads(done.read_text()) != [digest(target), digest(model)]:
                raise ValueError("Changed checkpoint")
            continue
        known = panel[3, :, :c].any(1)
        use, qty, p, times = forecast(panel[:, known, :c], c, model)
        with np.load(f) as z:
            d = {k: z[k] for k in ("ids", "actual", "repeat_tw", "price3")}
            if not c % 12:
                d.update(
                    {
                        k: z[k]
                        for k in (
                            "core",
                            "recent",
                            "past",
                            "unknown",
                            "launches",
                            "risk_mix",
                        )
                    }
                )
        np.testing.assert_array_equal(ids[known], d["ids"])
        np.testing.assert_allclose(panel[0, known, c : c + 12], d["actual"], atol=1e-6)
        for k, v in [
            ("direct", qty * p[:, None]),
            ("quantity", allocate(d["price3"][use].sum(1), qty)),
        ]:
            d[k] = d["price3"].copy()
            d[k][use] = v
        np.savez_compressed(
            target, **d, use=use, qty=qty, unit_price=p, times=times, seconds=sum(times)
        )
        done.write_text(json.dumps([digest(target), digest(model)]))
        print(c, times, flush=True)
    report(dest, NAMES)


if __name__ == "__main__":
    run()
