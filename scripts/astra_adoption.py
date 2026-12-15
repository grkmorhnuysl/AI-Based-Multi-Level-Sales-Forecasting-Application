"""Point-in-time adoption curves for newly observed Iowa item codes."""

import hashlib
import json
import time
from datetime import datetime, UTC
from pathlib import Path
from functools import lru_cache

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_catalog import YEARS, PARAM, snapshot, load_catalog
from astra_catalog_data import ROOT
from astra_catalog_report import report
from astra_store_history import OUT, digest
from astra_repeat import MEAN
from astra_recurrence_check import SOURCE

NAMES = ("risk_mix", "plain", "mean", "adoption")


def curves(frame, cut, ids):
    a = frame.loc[
        (frame.month >= cut - 12)
        & (frame.month < cut)
        & frame["item"].isin(ids)
        & (frame.units > 0)
    ].copy()
    a = a.sort_values("month")
    keys = ["item", "store"]
    a["lag"] = a.month - a.groupby(keys).month.transform("min")
    first = a[a.lag == 0].set_index(keys)
    if not first.index.is_unique:
        raise ValueError("Expected monthly store totals")
    n = first.groupby(level=0).size()
    out = {"reach": np.log1p(n), "units": np.log1p(first.units.groupby(level=0).mean())}
    for k in (1, 3):
        out[f"inflow{k}"] = (first.month >= cut - k).groupby(level=0).mean()
        eligible = first[first.month < cut - k]
        repeat = (
            a[a.lag.between(1, k)]
            .groupby(keys)
            .units.sum()
            .reindex(eligible.index, fill_value=0)
        )
        out[f"observed{k}"] = (
            eligible.groupby(level=0).size().reindex(n.index, fill_value=0) / n
        )
        out[f"repeat{k}"] = (repeat > 0).groupby(level=0).mean()
        out[f"refill{k}"] = (
            repeat.groupby(level=0).sum() / eligible.units.groupby(level=0).sum()
        )
    return pd.DataFrame(out).reindex(ids).to_numpy(dtype="float32")


def cohort(h):
    return h[3, :, -12:].any(1) & ~h[3, :, :-12].any(1)


def design(h, ids, frame):
    use = cohort(h)
    x, s = snapshot(h[:, use])
    extra = curves(frame, h.shape[-1], ids[use])
    return use, x.astype("float32"), extra, s


def learn(panel, cut, lookup, dest):
    h = panel[:, :, :cut]
    if cut < 36 or cut > panel.shape[-1]:
        raise ValueError("No closed window")
    rows = []
    for t in range(24, cut - 11, 3):
        mask, x, z, s = lookup(t)
        y = h[0, mask, t : t + 12]
        if not np.isfinite(y).all():
            raise ValueError("Missing sales")
        rows.append((x, z, s, y / s[:, None]))
    a, b, w, target = [np.concatenate(c) for c in zip(*rows, strict=True)]
    use, q, extra, scale = lookup(cut)

    def flatten(x, z, full):
        if full:
            x = np.concatenate(
                [x, np.broadcast_to(z[:, None, :], (*x.shape[:2], z.shape[1]))], axis=2
            )
        return x.reshape(-1, x.shape[-1])

    outputs = {}
    timing = {}
    for name, params in (("plain", PARAM), ("mean", MEAN), ("adoption", PARAM)):
        start = time.perf_counter()
        full = name != "plain"
        dm = xgb.QuantileDMatrix(
            flatten(a, b, full),
            label=target.ravel(),
            weight=np.repeat(w / w.mean(), 12),
            nthread=2,
        )
        model = xgb.train(params, dm, 80)
        model.save_model(dest / f"{name}.ubj")
        mid = time.perf_counter()
        pred = model.inplace_predict(flatten(q, extra, full)).reshape(-1, 12)
        outputs[name] = np.maximum(0, pred) * scale[:, None]
        timing[name] = [mid - start, time.perf_counter() - mid]
    return use, outputs, timing


def run():
    panel, ids, hashes = load_catalog()
    files = [
        Path(__file__),
        Path("docs/ASTRA_ADOPTION_PROTOCOL.md"),
        *[
            Path(f"scripts/astra_{k}.py")
            for k in (
                "catalog",
                "catalog_data",
                "catalog_report",
                "iowa",
                "iowa_data",
                "repeat",
                "report",
                "compare",
                "store_history",
                "recurrence_check",
            )
        ],
        *[OUT / f"{y}.npz" for y in range(2012, 2020)],
        *[SOURCE / f"{y}.npz" for y in YEARS],
    ]
    meta = dict(
        id="IA-ADOPTION-21",
        dataset="Iowa USD",
        source=hashes,
        models=NAMES,
        rounds=80,
        params=[PARAM, MEAN],
        train="2012 to previous December, quarterly from 2014 with 12 closed target months",
        validation=YEARS,
        test=None,
        features="snapshot + store adoption at 1 and 3 months",
        versions=[np.__version__, pd.__version__, xgb.__version__],
        files={str(p): digest(p) for p in files},
    )
    dest = (
        ROOT
        / "adoption"
        / hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
    )
    dest.mkdir(parents=True, exist_ok=True)
    print(dest, flush=True)
    manifest = dest / "manifest.json"
    if not manifest.exists():
        manifest.write_text(
            json.dumps(dict(meta, date=datetime.now(UTC).isoformat()), indent=2)
        )

    @lru_cache(maxsize=2)
    def stores(year):
        with np.load(OUT / f"{year}.npz") as z:
            if str(z["source"]) != hashes[year] or str(z["code"]) != digest(
                Path("scripts/astra_store_history.py")
            ):
                raise ValueError("Changed store cache")
            return pd.DataFrame({k: z[k] for k in ("item", "store", "month", "units")})

    @lru_cache(maxsize=None)
    def lookup(t):
        h = panel[:, :, :t]
        codes = ids[cohort(h)]
        frames = []
        for y in range(2012 + (t - 12) // 12, 2013 + (t - 1) // 12):
            df = stores(y)
            frames.append(
                df.loc[df.month.between(t - 12, t - 1) & df["item"].isin(codes)]
            )
        frame = pd.concat(frames)
        sums = frame.groupby(["item", "month"]).units.sum().unstack(fill_value=0)
        np.testing.assert_allclose(
            sums.reindex(index=codes, columns=range(t - 12, t), fill_value=0),
            h[2, cohort(h), -12:],
        )
        return design(h, ids, frame)

    for year in YEARS:
        folder = dest / str(year)
        folder.mkdir(exist_ok=True)
        target = dest / f"{year}.npz"
        done = folder / "done.json"
        if done.exists():
            for file, sha in json.loads(done.read_text()).items():
                if digest(Path(file)) != sha:
                    raise ValueError(file)
            continue
        start = time.perf_counter()
        cut = (year - 2012) * 12
        mask, pred, timing = learn(panel, cut, lookup, folder)
        with np.load(SOURCE / target.name) as f:
            d = {
                k: f[k]
                for k in (
                    "ids",
                    "recent",
                    "core",
                    "past",
                    "actual",
                    "risk_mix",
                    "unknown",
                    "launches",
                )
            }
        np.testing.assert_array_equal(ids[panel[3, :, :cut].any(1)], d["ids"])
        np.testing.assert_array_equal(ids[mask], d["ids"][d["recent"]])
        np.testing.assert_allclose(
            panel[0, mask, cut : cut + 12], d["actual"][d["recent"]]
        )
        for name, p in pred.items():
            d[name] = d["risk_mix"].copy()
            d[name][d["recent"]] = p
        np.savez_compressed(
            target, **d, seconds=time.perf_counter() - start, times=json.dumps(timing)
        )
        done.write_text(
            json.dumps({str(p): digest(p) for p in [target, *folder.glob("*.ubj")]})
        )
        print(year, timing, flush=True)
    report(dest, NAMES)


if __name__ == "__main__":
    run()
