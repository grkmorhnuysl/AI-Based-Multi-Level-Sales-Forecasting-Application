"""IA-TIMING-06. Calendar-conditioned occurrence and amount for non-core items."""

import hashlib
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_catalog import PARAM, YEARS, load_catalog, snapshot
from astra_catalog_report import report
from astra_iowa_data import digest
from astra_timing_data import OUT, load_labels

NAMES = ("life", "cycle", "peers", "hurdle")


def peer_signals(cash, keys):
    """Trailing aligned years. Exclude the focal SKU from both sums."""
    idx, unique = pd.factorize(keys)
    if (idx < 0).any():
        raise ValueError("Use empty strings for missing codes")

    def other(a):
        total = np.zeros((len(unique), 12))
        np.add.at(total, idx, a)
        return np.maximum(0, total[idx] - a)

    amounts = other(np.nansum(cash, 1))
    activity = other((cash > 0).sum(1))
    active = (keys != "")[:, None] & (amounts.sum(1, keepdims=True) > 0)

    def ratio(a):
        mean = a.mean(1, keepdims=True)
        return np.where(active, a / np.maximum(1e-9, mean), 1.0)

    return [ratio(amounts), ratio(activity), np.where(active, np.log1p(activity), 0.0)]


def design(h, ids, labels):
    cut = h.shape[-1]
    x, scale = snapshot(h)
    width = min(36, 12 * (cut // 12))
    cash = h[0, :, -width:]
    yes = cash > 0
    t = np.arange(width)
    last = np.maximum.accumulate(np.where(yes, t, -1), axis=1)
    prior = np.column_stack([np.full(len(yes), -1), last[:, :-1]])
    valid = yes & (prior >= 0)
    gaps = (t - prior) * valid
    count = np.maximum(1, valid.sum(1))
    period = gaps.sum(1) / count
    sd = np.sqrt(np.maximum(0, (gaps**2).sum(1) / count - period**2))
    age = width - last[:, -1, None] + np.arange(12)
    distance = age / np.maximum(1, period[:, None])
    yearly = cash.reshape(len(cash), -1, 12)
    idx = np.nansum(yearly, axis=1) / np.maximum(1, np.nansum(cash, 1)[:, None] / 12)
    occ = (yearly > 0).mean(1)
    cols = [
        idx,
        occ,
        age,
        distance,
        abs(distance - np.rint(distance)),
        np.broadcast_to(period[:, None], idx.shape),
        np.broadcast_to(sd[:, None], idx.shape),
    ]
    local = np.concatenate([x, np.stack(cols, axis=2)], axis=2)
    past = (
        labels.loc[labels.month < cut]
        .sort_values("month")
        .drop_duplicates("item_no", keep="last")
        .set_index("item_no")
    )
    current = past.reindex(ids, fill_value="")
    group = []
    for col in ("category_code", "vendor_number"):
        group.extend(peer_signals(yearly, current[col].to_numpy()))
    return (
        np.concatenate([local, np.stack(group, axis=2)], axis=2).astype("float32"),
        scale,
        local.shape[2],
    )


def mixture(p, quantiles):
    ordered = np.sort(np.maximum(0, quantiles), axis=1)
    level = np.maximum(0, 1 - 0.5 / np.maximum(p, 1e-12))
    result = np.zeros_like(level, dtype=float)
    left = np.zeros_like(level)
    for i, (lo, hi) in enumerate([(0, 0.1), (0.1, 0.3), (0.3, 0.5)]):
        result += np.clip((level - lo) / (hi - lo), 0, 1) * (ordered[:, i] - left)
        left = ordered[:, i]
    return result


def forecast(panel, ids, cut, labels):
    h = panel[:, :, :cut]
    if not h[3].any(1).all():
        raise ValueError("Unknown SKU at cutoff")
    rows = []
    for i in range(12, cut, 3):
        known = h[3, :, :i].any(1)
        if not known.any():
            continue
        x, s, _ = design(h[:, known, :i], ids[known], labels)
        y = h[0, known, i : i + 12]
        ok = np.isfinite(y)
        rows.append(
            (
                x[:, : y.shape[1]][ok],
                (y / s[:, None])[ok],
                np.broadcast_to(s[:, None], y.shape)[ok],
            )
        )
    train, y, w = [np.concatenate(c) for c in zip(*rows, strict=True)]
    del rows
    x, scale, k = design(h, ids, labels)
    test = x.reshape(-1, x.shape[2])
    cost = {}

    def learn(name, matrix, target, weight, query, **changes):
        t = time.perf_counter()
        params = {**PARAM, **changes}
        if params["objective"] == "binary:logistic":
            params.pop("quantile_alpha")
        dm = xgb.QuantileDMatrix(
            matrix, label=target, weight=weight / weight.mean(), nthread=2
        )
        model = xgb.train(params, dm, 80)
        fitted = time.perf_counter()
        pred = model.inplace_predict(query)
        cost[name] = [fitted - t, time.perf_counter() - fitted]
        return pred

    def amount(f):
        return np.maximum(0, f.reshape(len(ids), 12)) * scale[:, None]

    cycle = learn("cycle", train[:, :k], y, w, test[:, :k])
    peers = learn("peers", train, y, w, test)
    pos = y > 0
    prob = learn("prob", train, pos.astype(float), w, test, objective="binary:logistic")
    quantiles = np.column_stack(
        [
            learn(str(q), train[pos], y[pos], w[pos], test, quantile_alpha=q)
            for q in (0.1, 0.3, 0.5)
        ]
    )
    return {
        "cycle": amount(cycle),
        "peers": amount(peers),
        "hurdle": amount(mixture(prob, quantiles)),
    }, {
        "prob": prob.reshape(len(ids), 12),
        "prior": np.average(pos, weights=w),
        "freq": (h[0, :, -12:] > 0).mean(1, keepdims=True),
        "cost": json.dumps(cost),
    }


def run(parent):
    panel, ids, hashes = load_catalog()
    labels = load_labels(hashes)
    files = [
        Path(__file__),
        Path("docs/ASTRA_TIMING_PROTOCOL.md"),
        parent / "manifest.json",
        *[
            Path(f"scripts/astra_{name}.py")
            for name in [
                "catalog",
                "timing_data",
                "catalog_data",
                "iowa",
                "catalog_report",
            ]
        ],
        *[parent / f"{y}.npz" for y in YEARS],
        *[OUT / f"{y}.csv" for y in range(2012, 2020)],
    ]
    meta = {
        "id": "IA-TIMING-06",
        "sources": hashes,
        "dataset": "Iowa USD",
        "validation": YEARS,
        "train": "2012-01 to prior December",
        "test": None,
        "reference": "life",
        "params": PARAM,
        "rounds": 80,
        "hurdle": ["binary:logistic", 0.1, 0.3, 0.5],
        "models": NAMES,
        "files": {p.as_posix(): digest(p) for p in files},
        "versions": [np.__version__, pd.__version__, xgb.__version__],
    }
    out = (
        OUT / hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
    )
    out.mkdir(exist_ok=True)
    record = out / "manifest.json"
    if not record.exists():
        record.write_text(
            json.dumps({**meta, "date": datetime.now(UTC).isoformat()}, indent=2)
        )
    print(out, flush=True)
    for year in YEARS:
        path = out / f"{year}.npz"
        if path.exists():
            with np.load(path) as f:
                for name in f.files:
                    f[name]
            continue
        cut = (year - 2012) * 12
        with np.load(parent / path.name) as f:
            d = dict(f)
        known = panel[3, :, :cut].any(1)
        np.testing.assert_array_equal(ids[known], d["ids"])
        extra = ~d["core"]
        t = time.perf_counter()
        pred, aux = forecast(panel[:, known][:, extra], d["ids"][extra], cut, labels)
        for name, p in pred.items():
            if not np.isfinite(p).all() or (p < 0).any():
                raise ValueError("Bad forecast")
            d[name] = d["life"].copy()
            d[name][extra] = p
        d.update(**aux, seconds=time.perf_counter() - t)
        tmp = path.with_suffix(".tmp.npz")
        np.savez_compressed(tmp, **d)
        tmp.replace(path)
        print(year, d["seconds"], flush=True)
    report(out, NAMES)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
