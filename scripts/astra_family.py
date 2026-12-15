"""IA-FAMILY-11. Learn from descriptions known at each closed origin."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_catalog import PARAM, YEARS, load_catalog, snapshot
from astra_catalog_data import ROOT
from astra_catalog_report import report
from astra_family_data import OUT, load_labels
from astra_iowa import cohort
from astra_iowa_data import digest

SOURCE = ROOT / "timing" / "c3b21ba778e05ed3"
NAMES = ("clean", "packaging", "family", "smooth")


def peers(cash, keys):
    code, unique = pd.factorize(keys)
    totals = np.zeros((len(unique), 12))
    np.add.at(totals, code, cash)
    others = np.where((keys != "")[:, None], np.maximum(0, totals[code] - cash), 0)
    level = others.mean(1, keepdims=True)
    local = cash.mean(1, keepdims=True)
    return [
        np.broadcast_to(x, cash.shape)
        for x in (
            np.log1p(level),
            others / np.maximum(1, level),
            others[:, -3:].mean(1, keepdims=True) / np.maximum(1, level),
            local / np.maximum(1, level + local),
        )
    ]


def design(panel, ids, labels, cut):
    past = panel[:, :, :cut]
    known = past[3].any(1)
    core = cohort(past[0]) if cut >= 24 else np.zeros(len(ids), bool)
    keep = known & ~core
    x, scale = snapshot(past[:, keep])
    seen = (
        labels.loc[labels.month < cut]
        .sort_values("month")
        .drop_duplicates("item_no", keep="last")
        .set_index("item_no")
    )
    info = seen.loc[ids[known]]
    desc = (
        info.im_desc.str.upper().str.replace("[^A-Z0-9]+", " ", regex=True).str.strip()
    )
    pack = np.column_stack(
        [pd.to_numeric(info[c], errors="coerce") for c in ("pack", "bottle_volume_ml")]
        + [
            desc.str.contains(r"\b(?:GIFT|GLASS|GLASSES|HOLIDAY|PACK|VAP|W)\b"),
            desc.str.contains(r"\b(?:SOOH|SPECIAL ORDER|SO)\b"),
            desc.str.contains(r"\b(?:LIMITED|EDITION|SEASONAL)\b"),
            desc.str.len(),
        ]
    )[~core[known]]
    amounts = np.nan_to_num(past[0, known, -12:], nan=0.0)
    blocks = []
    for keys in (desc, desc.str.split().str[:2].str.join(" ")):
        blocks.extend(peers(amounts, keys.to_numpy()))
    full = np.concatenate(
        [
            x,
            np.broadcast_to(pack[:, None, :], (*x.shape[:2], pack.shape[1])),
            np.stack(blocks, axis=2)[~core[known]],
        ],
        axis=2,
    )
    return (
        keep,
        full.astype("float32"),
        scale,
        (x.shape[2], x.shape[2] + pack.shape[1], full.shape[2], full.shape[2]),
    )


def loss(pred, dm):
    d = pred - dm.get_label()
    w = dm.get_weight()
    r = np.hypot(d, 0.1)
    return w * (d / r + 0.2 * d), w * (0.01 / r**3 + 0.2)


def fit(panel, ids, labels, cut):
    h = panel[:, :, :cut]
    rows = []
    for t in range(12, cut, 3):
        use, x, s, _ = design(h, ids, labels, t)
        y = h[0, use, t : t + 12]
        ok = np.isfinite(y)
        rows.append(
            (
                x[:, : y.shape[1]][ok],
                (y / s[:, None])[ok],
                np.broadcast_to(s[:, None], y.shape)[ok],
            )
        )
    a, b, w = [np.concatenate(z) for z in zip(*rows, strict=True)]
    del rows
    mask, q, level, widths = design(h, ids, labels, cut)
    preds = {}
    times = []
    for name, n in zip(NAMES, widths, strict=True):
        start = time.perf_counter()
        dm = xgb.QuantileDMatrix(a[:, :n], label=b, weight=w / w.mean(), nthread=2)
        params = PARAM.copy()
        obj = None
        if name == "smooth":
            params.pop("quantile_alpha")
            params.update(objective="reg:squarederror", base_score=0.5)
            obj = loss
        model = xgb.train(params, dm, 80, obj=obj)
        mid = time.perf_counter()
        p = model.inplace_predict(q[:, :, :n].reshape(-1, n))
        preds[name] = np.maximum(0, p.reshape(-1, 12)) * level[:, None]
        times.append([mid - start, time.perf_counter() - mid])
        del dm, model
    return mask, preds, np.array(times)


def run():
    panel, ids, hashes = load_catalog()
    labels = load_labels(hashes)
    paths = [
        Path(__file__),
        Path("docs/ASTRA_FAMILY_PROTOCOL.md"),
        *[
            Path(f"scripts/astra_{n}.py")
            for n in (
                "family_data",
                "catalog_data",
                "catalog",
                "catalog_report",
                "iowa",
                "report",
                "compare",
            )
        ],
        *[SOURCE / f"{year}.npz" for year in YEARS],
        *OUT.glob("*.csv"),
    ]
    meta = {
        "id": "IA-FAMILY-11",
        "dataset": "Iowa USD",
        "hashes": hashes,
        "params": PARAM,
        "rounds": 80,
        "models": NAMES,
        "features": "snapshot, packaging, other code revenue by name and prefix",
        "smooth": {"epsilon": 0.1, "quadratic": 0.1, "base_score": 0.5},
        "train": "2012 through previous December",
        "validation": YEARS,
        "test": None,
        "versions": [np.__version__, pd.__version__, xgb.__version__],
        "files": {p.as_posix(): digest(p) for p in paths},
    }
    dest = (
        OUT / hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
    )
    dest.mkdir(exist_ok=True)
    print(dest, flush=True)
    manifest = dest / "manifest.json"
    if not manifest.exists():
        manifest.write_text(
            json.dumps(dict(meta, date=datetime.now(UTC).isoformat()), indent=2)
        )
    for year in YEARS:
        target = dest / f"{year}.npz"
        if target.exists():
            continue
        start = time.perf_counter()
        cut = 12 * (year - 2012)
        mask, preds, times = fit(panel, ids, labels, cut)
        with np.load(SOURCE / target.name) as f:
            d = {
                k: f[k]
                for k in (
                    "ids",
                    "actual",
                    "past",
                    "core",
                    "recent",
                    "life",
                    "risk_mix",
                    "unknown",
                    "launches",
                    "seasonal",
                )
            }
        known = panel[3, :, :cut].any(1)
        np.testing.assert_array_equal(ids[known], d["ids"])
        np.testing.assert_array_equal(ids[mask], d["ids"][~d["core"]])
        np.testing.assert_array_equal(panel[0, known, cut : cut + 12], d["actual"])
        for name, p in preds.items():
            assert np.isfinite(p).all()
            d[name] = d["life"].copy()
            d[name][~d["core"]] = p
        tmp = target.with_suffix(".tmp.npz")
        np.savez_compressed(tmp, **d, seconds=time.perf_counter() - start, times=times)
        tmp.replace(target)
        print(year, flush=True)
    report(dest, ("life", "risk_mix", "seasonal", *NAMES))


if __name__ == "__main__":
    run()
