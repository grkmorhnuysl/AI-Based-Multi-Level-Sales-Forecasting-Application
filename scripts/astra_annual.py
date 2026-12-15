"""Annual market share and proportional temporal disaggregation, development only."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_catalog_data import ROOT, load_catalog
from astra_catalog_report import report
from astra_iowa_data import digest
from astra_recurrence_check import SOURCE, MEAN, YEARS, budget, train

NAMES = ("risk_mix", "repeat_tw", "calendar", "persist", "half", "annual")


def annual_design(h):
    use = (h[0, :, -12:] > 0).sum(1) >= 9
    cash, stores, units, rows = h[:, use]
    year = cash[:, -12:]
    if not np.isfinite(year).all():
        raise ValueError("Incomplete base")
    scale = year.sum(1)
    company = np.nansum(h[0], axis=0)
    if not np.all(company > 0):
        raise ValueError("Missing month")
    share = scale / company[-12:].sum()
    cols = [
        np.log(scale),
        h.shape[2] - (rows > 0).argmax(1),
        (year > 0).sum(1),
        year.max(1) / scale,
    ]
    for v in (
        cash / company,
        stores,
        units,
        rows,
        cash / np.maximum(1, units),
        cash / np.maximum(1, stores),
    ):
        avg = v[:, -12:].mean(1)
        norm = v / np.maximum(1e-12, avg[:, None])
        cols.extend([np.log1p(avg), norm[:, -12:].std(1)])
        for k in (1, 3, 6):
            cols.append(norm[:, -k:].mean(1))
        cols.append(norm[:, -24:-12].mean(1))
    return use, np.column_stack(cols).astype("float32"), scale, share


def allocate(total, shape):
    den = shape.sum(1)
    if np.any(den <= 0) or np.any(shape < 0) or not np.isfinite(shape).all():
        raise ValueError("Invalid proportions")
    result = shape / den[:, None] * total[:, None]
    np.testing.assert_allclose(result.sum(1), total)
    return result


def forecast(panel, cut, path):
    if cut < 36 or cut > panel.shape[-1]:
        raise ValueError("Need a closed annual training label")
    h = panel[:, :, :cut]
    start = time.perf_counter()
    rows = []
    for t in range(24, cut - 11, 3):
        use, x, w, base = annual_design(h[:, :, :t])
        target = h[0, :, t : t + 12]
        if target.shape[1] != 12 or not np.isfinite(target).all():
            raise ValueError("Incomplete annual target")
        rows.append((x, target[use].sum(1) / target.sum() / base, w))
    a, b, w = [np.concatenate(v) for v in zip(*rows, strict=True)]
    dm = xgb.QuantileDMatrix(a, label=b, weight=w / w.mean(), nthread=2)
    model = xgb.train(MEAN, dm, 80)
    model.save_model(path / "annual.ubj")
    mid = time.perf_counter()
    use, q, _, share = annual_design(h)
    calendar = budget(np.nansum(h[0], 0))
    fixed = share * calendar.sum()
    total = model.inplace_predict(q) * fixed
    end = time.perf_counter()
    active, monthly = train(h, path / "monthly.ubj")
    np.testing.assert_array_equal(use, active)
    return (
        use,
        dict(
            repeat_tw=monthly,
            annual=allocate(total, monthly),
            calendar=allocate(total, calendar[None, :]),
            persist=allocate(fixed, monthly),
            half=allocate((total + monthly.sum(1)) / 2, monthly),
        ),
        [mid - start, end - mid, time.perf_counter() - end],
    )


def run():
    panel, ids, hashes = load_catalog()
    files = [
        Path(__file__),
        Path("docs/ASTRA_ANNUAL_PROTOCOL.md"),
        SOURCE / "manifest.json",
        *[SOURCE / f"{y}.npz" for y in YEARS],
        *[
            Path(f"scripts/astra_{n}.py")
            for n in (
                "recurrence_check",
                "recurrence",
                "catalog_data",
                "catalog_report",
                "share",
                "repeat",
                "catalog",
                "iowa",
                "iowa_data",
                "report",
                "compare",
            )
        ],
    ]
    meta = dict(
        id="IA-ANNUAL-18",
        dataset="Iowa USD",
        source=hashes,
        models=NAMES,
        params=MEAN,
        rounds=80,
        train="2012 through prior December",
        validation=YEARS,
        test=None,
        features="annual_design + recurrence",
        versions=[np.__version__, xgb.__version__, pd.__version__],
        files={p.as_posix(): digest(p) for p in files},
    )
    dest = (
        ROOT
        / "annual"
        / hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
    )
    print(dest, flush=True)
    dest.mkdir(parents=True, exist_ok=True)
    manifest = dest / "manifest.json"
    if not manifest.exists():
        manifest.write_text(
            json.dumps(dict(meta, date=datetime.now(UTC).isoformat()), indent=2)
        )
    for year in YEARS:
        p = dest / str(year)
        p.mkdir(exist_ok=True)
        target = dest / f"{year}.npz"
        checkpoint = p / "done.json"
        if checkpoint.exists():
            for file, sha in json.loads(checkpoint.read_text()).items():
                if digest(Path(file)) != sha:
                    raise ValueError(file)
            continue
        cut = (year - 2012) * 12
        known = panel[3, :, :cut].any(1)
        use, preds, times = forecast(panel[:, known], cut, p)
        with np.load(SOURCE / target.name) as f:
            d = {
                k: f[k]
                for k in (
                    "actual",
                    "ids",
                    "past",
                    "core",
                    "recent",
                    "risk_mix",
                    "unknown",
                    "launches",
                )
            }
            np.testing.assert_array_equal(ids[known], d["ids"])
            np.testing.assert_array_equal(use, f["take"])
            np.testing.assert_allclose(
                preds["repeat_tw"], f["repeat_tw"][use], rtol=1e-6
            )
            np.testing.assert_allclose(
                panel[0, known, cut : cut + 12], d["actual"], atol=1e-6
            )
        for k, v in preds.items():
            d[k] = d["risk_mix"].copy()
            d[k][use] = v
        tmp = p / "partial.npz"
        np.savez_compressed(tmp, **d, seconds=sum(times), times=times)
        tmp.replace(target)
        checkpoint.write_text(
            json.dumps(
                {
                    str(f): digest(f)
                    for f in (target, p / "annual.ubj", p / "monthly.ubj")
                }
            )
        )
        print(year, times, flush=True)
    report(dest, NAMES)


if __name__ == "__main__":
    run()
