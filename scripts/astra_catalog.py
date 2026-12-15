"""IA-CATALOG-04. Keep historical predictions intact and extend to known codes."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import xgboost as xgb
from astra_catalog_data import MODELS, PARENT, ROOT, load_catalog
from astra_iowa import PARAMS, features
from astra_iowa_data import digest

YEARS = (2018, 2019, 2020)
PARAM = {**PARAMS, "objective": "reg:quantileerror", "quantile_alpha": 0.5}


def snapshot(history):
    recorded = history[3] > 0
    if not recorded.any(1).all():
        raise ValueError("Unknown code at snapshot")
    age = history.shape[2] - recorded.argmax(1)
    x, _, seasonal, _ = features(history[:3])
    cash = history[0, :, -12:]
    eligible = (np.arange(12, 0, -1) <= age[:, None]) & np.isfinite(cash)
    count = eligible.sum(1)
    scale = np.maximum(1, np.nansum(cash, axis=1) / np.maximum(1, count))
    stores = history[1, :, -12:]
    extra = np.column_stack(
        [
            np.log1p(age),
            count,
            recorded[:, -12:].sum(1),
            np.nansum(cash[:, -3:], 1) / scale,
            stores[:, -1] / np.maximum(1, stores.max(1)),
            seasonal.max(1) / scale,
        ]
    )
    return np.concatenate(
        [x, np.broadcast_to(extra[:, None, :], (*x.shape[:2], extra.shape[1]))], 2
    ), scale


def life(history):
    rows = []
    for cut in range(12, history.shape[-1], 3):
        known = history[3, :, :cut].any(1)
        if not known.any():
            continue
        x, s = snapshot(history[:, known, :cut])
        target = history[0, known, cut : cut + 12]
        ok = np.isfinite(target)
        rows.append(
            (
                x[:, : target.shape[1]][ok].astype("float32"),
                (target / s[:, None])[ok],
                np.broadcast_to(s[:, None], target.shape)[ok],
            )
        )
    x, y, w = [np.concatenate(c) for c in zip(*rows, strict=True)]
    del rows
    dm = xgb.QuantileDMatrix(x, label=y, weight=w / w.mean(), nthread=2)
    del x
    model = xgb.train(PARAM, dm, 80)
    query, s = snapshot(history)
    factor = model.inplace_predict(query.reshape(-1, query.shape[-1]))
    return np.maximum(0, factor.reshape(len(s), 12)) * s[:, None]


def issue(panel, ids, cut, core_ids, core_pred, booster):
    past = panel[:, :, :cut]
    known = past[3].any(1)
    history = past[:, known]
    labels = ids[known]
    core = np.isin(labels, core_ids)
    if not np.array_equal(labels[core], core_ids):
        raise ValueError("Parent mismatch")
    x, scale, seasonal, _ = features(history[:3])
    # Position 14 is the cohort seasonal index in the locked feature schema.
    x[:, :, 14] = features(history[:3, core])[0][0, :, 14]
    extra = x[~core]
    factor = booster.inplace_predict(extra.reshape(-1, extra.shape[-1]))
    fallback = seasonal.copy()
    fallback[core] = core_pred
    transfer = fallback.copy()
    transfer[~core] = scale[~core, None] * np.maximum(0, factor.reshape(-1, 12))
    lifecycle = fallback.copy()
    lifecycle[~core] = life(history[:, ~core])
    return {
        "seasonal": seasonal,
        "fallback": fallback,
        "transfer": transfer,
        "life": lifecycle,
        "ids": labels,
        "core": core,
        "recent": ~history[3, :, :-12].any(1),
        "past": history[0],
    }


def run():
    panel, ids, hashes = load_catalog()
    files = [
        Path(__file__),
        Path("scripts/astra_catalog_data.py"),
        Path("docs/ASTRA_CATALOG_PROTOCOL.md"),
        Path("scripts/astra_iowa.py"),
    ]
    for year in YEARS:
        lock = json.loads((PARENT / "forward" / f"lock-{year}.json").read_text())
        if not all(digest(Path(k)) == v for k, v in lock["files"].items()):
            raise ValueError("Parent lock invalid")
        files.extend([MODELS / f"{year}.ubj", PARENT / "forward" / f"issue-{year}.npz"])
    meta = {
        "id": "IA-CATALOG-04",
        "dataset": "Iowa wholesale USD",
        "sources": hashes,
        "files": {p.as_posix(): digest(p) for p in files},
        "years": YEARS,
        "train": "2012 to previous December",
        "test": None,
        "params": PARAM,
        "rounds": 80,
        "versions": [np.__version__, xgb.__version__],
    }
    out = (
        ROOT
        / hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
    )
    out.mkdir(parents=True, exist_ok=True)
    manifest = out / "manifest.json"
    if not manifest.exists():
        manifest.write_text(
            json.dumps({**meta, "date": datetime.now(UTC).isoformat()}, indent=2)
        )
    print(out, flush=True)
    for year in YEARS:
        path = out / f"{year}.npz"
        if path.exists():
            with np.load(path) as f:
                for key in f.files:
                    f[key]
            continue
        cut = (year - 2012) * 12
        model = xgb.Booster()
        model.load_model(MODELS / f"{year}.ubj")
        t = time.perf_counter()
        with np.load(PARENT / "forward" / f"issue-{year}.npz") as f:
            np.testing.assert_allclose(
                panel[0, np.isin(ids, f["ids"]), :cut], f["past"], atol=1e-7
            )
            result = issue(panel, ids, cut, f["ids"], f["local"], model)
        elapsed = time.perf_counter() - t
        known = panel[3, :, :cut].any(1)
        y = panel[0, :, cut : cut + 12]
        if not np.isfinite(y).all():
            raise ValueError("Incomplete labels")
        for k in ("seasonal", "fallback", "transfer", "life"):
            p = result[k]
            if p.shape != y[known].shape or not np.isfinite(p).all() or (p < 0).any():
                raise ValueError("Invalid predictions")
        temp = path.with_suffix(".tmp.npz")
        np.savez_compressed(
            temp,
            **result,
            actual=y[known],
            unknown=y[~known].sum(),
            launches=panel[3, ~known, cut : cut + 12].any(1).sum(),
            seconds=elapsed,
        )
        temp.replace(path)
        print(year, elapsed, flush=True)


if __name__ == "__main__":
    run()
