"""Calendar-month group calibration from three completed fixed-origin forecasts."""

import hashlib
import json
import time
from datetime import datetime, UTC
from pathlib import Path
import numpy as np
import pandas as pd
import xgboost as xgb
from astra_catalog_data import ROOT, load_catalog
from astra_catalog_report import report
from astra_recurrence_check import SOURCE, train, MEAN, YEARS, digest
from astra_timing_data import OUT, load_labels

COLS = ("category_code", "vendor_number")
NAMES = ("repeat_tw", "risk_mix", "category", "vendor", "group_mix")


def keys_at(labels, ids, cut):
    info = (
        labels.loc[labels.month < cut]
        .sort_values("month")
        .drop_duplicates("item_no", keep="last")
        .set_index("item_no")
    )
    return info[list(COLS)].reindex(ids, fill_value="").to_numpy(str)


def factors(history, year, keys, j):
    out = np.ones((len(keys), 12))
    for k in np.unique(keys[:, j]):
        take = keys[:, j] == k
        if not k or take.sum() < 10:
            continue
        records = []
        for t in range(year - 3, year):
            old, p, y = history[t]
            keep = old[:, j] == k
            if keep.sum() < 10:
                break
            records.append((p[keep], y[keep]))
        if len(records) != 3:
            continue
        w, y = [np.concatenate(a) for a in zip(*records, strict=True)]
        if not np.isfinite(w + y).all() or (w <= 0).any():
            raise ValueError("Invalid calibration history")
        ratio = y / w
        idx = np.argsort(ratio, axis=0)
        cumulative = np.cumsum(np.take_along_axis(w, idx, axis=0), axis=0)
        pos = (cumulative >= cumulative[-1] / 2).argmax(0)
        out[take] = (1 + ratio[idx[pos, np.arange(12)], np.arange(12)]) / 2
    return out


def run():
    panel, ids, hashes = load_catalog()
    labels = load_labels(hashes)
    files = [
        Path(__file__),
        Path("docs/ASTRA_GROUP_PROTOCOL.md"),
        *[OUT / f"{year}.csv" for year in range(2012, 2020)],
        *[SOURCE / f"{y}.npz" for y in YEARS],
        *[
            Path(f"scripts/astra_{k}.py")
            for k in (
                "recurrence_check",
                "recurrence",
                "catalog",
                "catalog_data",
                "catalog_report",
                "share",
                "timing_data",
                "iowa",
                "iowa_data",
                "report",
                "compare",
                "repeat",
            )
        ],
    ]
    meta = dict(
        id="IA-GROUP-25",
        dataset="Iowa USD",
        source=hashes,
        params=MEAN,
        rounds=80,
        models=NAMES,
        train="expanding 2012+, calibration previous 3 closed January paths",
        validation=YEARS,
        test=None,
        features=list(COLS),
        minimum=10,
        shrinkage=0.5,
        versions=[np.__version__, pd.__version__, xgb.__version__],
        files={str(f): digest(f) for f in files},
    )
    dest = (
        ROOT
        / "group"
        / hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
    )
    dest.mkdir(parents=True, exist_ok=True)
    print(dest, flush=True)
    manifest = dest / "manifest.json"
    if not manifest.exists():
        manifest.write_text(
            json.dumps(dict(meta, date=datetime.now(UTC).isoformat()), indent=2)
        )
    history = {}
    for year in range(2015, 2021):
        start = time.perf_counter()
        path = dest / str(year)
        path.mkdir(exist_ok=True)
        done = path / "done.json"
        closed = path / "closed.npz"
        if not done.exists():
            cut = (year - 2012) * 12
            h = panel[:, :, :cut]
            known = h[3].any(1)
            m, p = train(h[:, known], path / "repeat.ubj")
            keys = keys_at(labels, ids[known][m], cut)
            files = [closed, path / "repeat.ubj"]
            if year in YEARS:
                t = time.perf_counter()
                cat, vendor = [factors(history, year, keys, j) for j in (0, 1)]
                target = dest / f"{year}.npz"
                with np.load(SOURCE / target.name) as z:
                    d = {
                        k: z[k]
                        for k in (
                            "ids",
                            "core",
                            "recent",
                            "unknown",
                            "launches",
                            "past",
                            "actual",
                            "repeat_tw",
                            "risk_mix",
                        )
                    }
                    np.testing.assert_array_equal(d["ids"], ids[known])
                    np.testing.assert_array_equal(z["take"], m)
                    np.testing.assert_allclose(d["repeat_tw"][m], p, rtol=1e-6)
                for k, w in zip(
                    NAMES[2:], (cat, vendor, (cat + vendor) / 2), strict=True
                ):
                    d[k] = d["repeat_tw"].copy()
                    d[k][m] *= w
                np.savez_compressed(
                    target,
                    **d,
                    seconds=time.perf_counter() - start,
                    calibration=time.perf_counter() - t,
                )
                files.append(target)
            np.savez_compressed(
                closed,
                keys=keys,
                pred=p,
                y=panel[0, known, cut : cut + 12][m],
                ids=ids[known][m],
            )
            done.write_text(json.dumps({str(f): digest(f) for f in files}))
        for f, sha in json.loads(done.read_text()).items():
            if digest(Path(f)) != sha:
                raise ValueError(f)
        with np.load(closed) as z:
            history[year] = (z["keys"], z["pred"], z["y"])
        print(year, round(time.perf_counter() - start, 3), flush=True)
    report(dest, NAMES)


if __name__ == "__main__":
    run()
